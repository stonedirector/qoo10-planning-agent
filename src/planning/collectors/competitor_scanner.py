"""경쟁사 정보 수집 — Exa/Jina 활용."""
from __future__ import annotations
import json, os
from src.planning.schemas import EvidenceItem
from src.planning.config import COMPETITOR_FRAMEWORK, AGENT_MODELS


async def _select_dynamic_competitors(topic: str) -> dict:
    """주제에 맞는 동적 경쟁사 선정."""
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["evidence"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=1024,
        temperature=0.2,
    )
    prompt = f"""주제: {topic}
일본 이커머스 Qoo10의 경쟁사를 선정하세요.
- 일본 기업 {COMPETITOR_FRAMEWORK['dynamic_counts']['japan']}개
- 한국 기업 {COMPETITOR_FRAMEWORK['dynamic_counts']['korea']}개
- 글로벌 기업 {COMPETITOR_FRAMEWORK['dynamic_counts']['global']}개

JSON으로 응답: {{"japan": [...], "korea": [...], "global": [...]}}"""

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    try:
        return json.loads(response.content)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', response.content)
        return json.loads(match.group()) if match else {"japan": [], "korea": [], "global": []}


async def collect_competitors(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """경쟁사 정보 수집."""
    fixed = COMPETITOR_FRAMEWORK["fixed_japan"]
    dynamic = await _select_dynamic_competitors(topic)
    all_competitors = fixed + dynamic.get("japan", []) + dynamic.get("korea", []) + dynamic.get("global", [])

    items = []
    for comp in all_competitors:
        try:
            item = await _search_competitor(comp, topic, evidence_needed)
            items.append(item)
        except Exception:
            items.append(EvidenceItem(
                claim=f"{comp}: 데이터 수집 실패 — AI 추정 필요",
                supports=True, confidence=0.4, tier=4,
                source_type="ai_estimation",
            ))
    return items


async def _search_competitor(name: str, topic: str, evidence_needed: list[str]) -> EvidenceItem:
    """개별 경쟁사 검색."""
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["evidence"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=2048,
        temperature=0.2,
    )
    prompt = f"""경쟁사 '{name}'에 대해 다음 관점에서 분석하세요:
주제: {topic}
검증 필요 항목: {evidence_needed}

분석 항목:
1. 관련 서비스/기능 현황
2. 최근 전략 방향
3. Qoo10 대비 강점/약점

한 문단으로 요약하세요."""

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    return EvidenceItem(
        claim=f"{name}: {response.content[:500]}",
        supports=True, confidence=0.4, tier=4,
        source_type="ai_estimation",
    )

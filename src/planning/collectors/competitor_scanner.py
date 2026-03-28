"""경쟁사 정보 수집 — Exa 검색 → AI 분석 → Tier 기반 신뢰도."""
from __future__ import annotations
import json, os, re
from src.planning.schemas import EvidenceItem
from src.planning.config import COMPETITOR_FRAMEWORK, AGENT_MODELS


async def _select_dynamic_competitors(topic: str) -> dict:
    """주제에 맞는 동적 경쟁사 선정 (LLM)."""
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
        match = re.search(r'\{[\s\S]*\}', response.content)
        return json.loads(match.group()) if match else {"japan": [], "korea": [], "global": []}


def _get_exa_client():
    """Exa 클라이언트 반환. API 키 없으면 None."""
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _search_competitor_exa(name: str, topic: str) -> EvidenceItem | None:
    """Exa로 경쟁사 공식 정보 검색. 실패 시 None."""
    import asyncio
    exa = _get_exa_client()
    if not exa:
        return None

    try:
        result = await asyncio.to_thread(
            exa.search_and_contents,
            f"{name} {topic} 公式 IR 戦略",
            num_results=3,
            text=True,
            use_autoprompt=True,
        )
        if not result.results:
            return None

        texts = []
        source_url = None
        tier = 3  # 기본: 뉴스/기사
        for r in result.results:
            texts.append(r.text[:300] if r.text else "")
            if not source_url:
                source_url = r.url
            # Tier 판정: 공식 IR이면 Tier 1
            url_lower = (r.url or "").lower()
            if any(k in url_lower for k in ["ir.", "/ir/", "investor", "annual-report", "有価証券"]):
                tier = 1
            elif any(k in url_lower for k in [".go.jp", "statista", "meti.go.jp"]):
                tier = 1

        combined = " ".join(t for t in texts if t)[:500]
        confidence = {1: 0.95, 2: 0.80, 3: 0.65, 4: 0.40}[tier]

        return EvidenceItem(
            claim=f"{name}: {combined}",
            supports=True,
            confidence=confidence,
            tier=tier,
            source_url=source_url,
            source_type="exa_search",
        )
    except Exception:
        return None


async def _search_competitor_llm(name: str, topic: str, evidence_needed: list[str]) -> EvidenceItem:
    """LLM fallback (Tier 4)."""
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

분석: 1. 관련 서비스/기능 2. 전략 방향 3. Qoo10 대비 강약점
한 문단으로 요약."""

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    return EvidenceItem(
        claim=f"{name}: {response.content[:500]}",
        supports=True, confidence=0.4, tier=4,
        source_type="ai_estimation",
    )


async def _search_competitor(name: str, topic: str, evidence_needed: list[str]) -> EvidenceItem:
    """Exa 먼저 시도 → 실패 시 LLM fallback."""
    exa_result = await _search_competitor_exa(name, topic)
    if exa_result:
        return exa_result
    return await _search_competitor_llm(name, topic, evidence_needed)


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

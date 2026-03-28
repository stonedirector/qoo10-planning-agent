"""시장 데이터 수집 — Tier 순서대로 시도."""
from __future__ import annotations
import json, os
from src.planning.schemas import EvidenceItem
from src.planning.config import AGENT_MODELS


async def collect_market_data(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """evidence_needed 항목별로 시장 데이터 수집."""
    items = []
    for need in evidence_needed:
        item = await _search_for_evidence(need, topic)
        items.append(item)
    return items


async def _search_for_evidence(need: str, topic: str) -> EvidenceItem:
    """개별 항목에 대해 Tier 순서로 검색 시도."""
    # Tier 4 fallback: AI 추정
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["evidence"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=1024,
        temperature=0.2,
    )
    prompt = f"""다음 항목에 대한 데이터를 제공하세요:
항목: {need}
주제: {topic}
가능하면 구체적 수치와 출처를 포함하세요.
한 문단으로 답변하세요."""

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    return EvidenceItem(
        claim=response.content[:500],
        supports=True, confidence=0.4, tier=4,
        source_type="ai_estimation",
    )

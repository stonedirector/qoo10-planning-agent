"""시장 데이터 수집 — Exa 검색(Tier 1~3) → LLM fallback(Tier 4)."""
from __future__ import annotations
import json, os, re
import asyncio
from src.planning.schemas import EvidenceItem
from src.planning.config import AGENT_MODELS


def _get_exa_client():
    """Exa 클라이언트 반환. API 키 없으면 None."""
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _search_exa(need: str, topic: str) -> EvidenceItem | None:
    """Exa로 시장 데이터 검색. 공식 소스 우선."""
    exa = _get_exa_client()
    if not exa:
        return None

    try:
        result = await asyncio.to_thread(
            exa.search_and_contents,
            f"{topic} {need} 市場規模 統計 レポート",
            num_results=3,
            text=True,
            use_autoprompt=True,
        )
        if not result.results:
            return None

        texts = []
        source_url = None
        tier = 3
        for r in result.results:
            texts.append(r.text[:300] if r.text else "")
            if not source_url:
                source_url = r.url
            url_lower = (r.url or "").lower()
            if any(k in url_lower for k in [".go.jp", "statista", "meti.go.jp", "ir.", "/ir/", "annual"]):
                tier = 1

        combined = " ".join(t for t in texts if t)[:500]
        confidence = {1: 0.95, 2: 0.80, 3: 0.65, 4: 0.40}[tier]

        return EvidenceItem(
            claim=combined,
            supports=True,
            confidence=confidence,
            tier=tier,
            source_url=source_url,
            source_type="exa_search",
        )
    except Exception:
        return None


async def _search_llm(need: str, topic: str) -> EvidenceItem:
    """LLM fallback (Tier 4)."""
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


async def _search_for_evidence(need: str, topic: str) -> EvidenceItem:
    """Exa 먼저 → LLM fallback."""
    exa_result = await _search_exa(need, topic)
    if exa_result:
        return exa_result
    return await _search_llm(need, topic)


async def collect_market_data(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """evidence_needed 항목별로 시장 데이터 수집."""
    items = []
    for need in evidence_needed:
        item = await _search_for_evidence(need, topic)
        items.append(item)
    return items

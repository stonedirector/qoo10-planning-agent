"""시장 데이터 수집 — Exa deep search 다층 전략."""
from __future__ import annotations
import os, asyncio
from src.planning.schemas import EvidenceItem

# Tier 1 판별용 패턴
TIER1_PATTERNS = ["ir.", "/ir/", "investor", "annual-report", "10-k", "有価証券", "sec.gov", "edinet"]
TIER1_DOMAINS = [".go.jp", "statista.com", "meti.go.jp", "yanoresearch.com", "mordorintelligence.com"]

# 공신력 높은 통계 도메인
STAT_DOMAINS = [
    "statista.com", "yanoresearch.com", "meti.go.jp", "mordorintelligence.com",
    "grandviewresearch.com", "imarcgroup.com", "euromonitor.com",
]


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


def _judge_tier(url: str) -> int:
    url_lower = (url or "").lower()
    if any(p in url_lower for p in TIER1_PATTERNS):
        return 1
    if any(d in url_lower for d in TIER1_DOMAINS):
        return 1
    return 3


async def _search_stat_sources(need: str, topic: str) -> list[EvidenceItem]:
    """전략 1: 공신력 높은 통계 도메인에서 deep search."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"Japan {need} market size statistics 2024 2025",
            type="deep",
            num_results=3,
            include_domains=STAT_DOMAINS,
            contents={"text": {"max_characters": 3000}},
        )
        for hit in (r.results or []):
            tier = _judge_tier(hit.url)
            text = (hit.text or "")[:500]
            if text.strip():
                items.append(EvidenceItem(
                    claim=f"[통계] {text}",
                    supports=True,
                    confidence={1: 0.95, 3: 0.65}[tier],
                    tier=tier,
                    source_url=hit.url,
                    source_type="exa_stat",
                ))
    except Exception:
        pass
    return items


async def _search_research(need: str, topic: str) -> list[EvidenceItem]:
    """전략 2: 리서치 보고서 카테고리 deep search."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"{topic} {need} market report analysis forecast",
            type="deep",
            category="research paper",
            num_results=3,
            contents={"text": {"max_characters": 2000}},
        )
        for hit in (r.results or []):
            tier = _judge_tier(hit.url)
            text = (hit.text or "")[:500]
            if text.strip():
                items.append(EvidenceItem(
                    claim=f"[리서치] {text}",
                    supports=True,
                    confidence={1: 0.95, 3: 0.65}.get(tier, 0.65),
                    tier=tier,
                    source_url=hit.url,
                    source_type="exa_research",
                ))
    except Exception:
        pass
    return items


async def _search_news(need: str, topic: str) -> list[EvidenceItem]:
    """전략 3: 뉴스에서 최신 시장 데이터 검색."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"Japan {need} {topic} market 2024 2025",
            type="deep",
            category="news",
            num_results=3,
            start_published_date="2024-01-01",
            contents={"text": {"max_characters": 2000}},
        )
        for hit in (r.results or []):
            tier = _judge_tier(hit.url)
            text = (hit.text or "")[:400]
            if text.strip():
                items.append(EvidenceItem(
                    claim=f"[뉴스] {text}",
                    supports=True,
                    confidence={1: 0.95, 3: 0.65}.get(tier, 0.65),
                    tier=tier,
                    source_url=hit.url,
                    source_type="exa_news",
                ))
    except Exception:
        pass
    return items


async def _search_for_evidence(need: str, topic: str) -> list[EvidenceItem]:
    """3가지 전략으로 시장 데이터 수집."""
    results = await asyncio.gather(
        _search_stat_sources(need, topic),
        _search_research(need, topic),
        _search_news(need, topic),
    )
    items = []
    for batch in results:
        items.extend(batch)
    if not items:
        items.append(EvidenceItem(
            claim=f"{need}: Exa 검색 결과 없음 — 수동 분석 필요",
            supports=True, confidence=0.3, tier=4,
            source_type="pending_analysis",
        ))
    return items


async def collect_market_data(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """evidence_needed 항목별로 시장 데이터 다층 수집."""
    all_items = []
    for need in evidence_needed:
        items = await _search_for_evidence(need, topic)
        all_items.extend(items)
    return all_items

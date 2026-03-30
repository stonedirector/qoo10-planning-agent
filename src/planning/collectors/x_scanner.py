"""X(Twitter) 소셜미디어 수집 — Exa deep search."""
from __future__ import annotations
import os, asyncio
from src.planning.schemas import EvidenceItem

X_DOMAINS = ["x.com", "twitter.com"]


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _search_x_topic(query: str, num_results: int = 5) -> list[EvidenceItem]:
    """X/Twitter에서 특정 주제 검색."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            query,
            type="deep",
            num_results=num_results,
            include_domains=X_DOMAINS,
            contents={"text": {"max_characters": 1000}},
        )
        for hit in (r.results or []):
            text = (hit.text or "").strip()
            if not text:
                continue
            items.append(EvidenceItem(
                claim=f"[X] {text[:500]}",
                supports=True,
                confidence=0.60,
                tier=3,
                source_url=hit.url,
                source_type="x_social",
            ))
    except Exception:
        pass
    return items


async def _search_x_recent(query: str, num_results: int = 5) -> list[EvidenceItem]:
    """X/Twitter 최신 트렌드 검색 (2024~ 날짜 필터)."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            query,
            type="deep",
            num_results=num_results,
            include_domains=X_DOMAINS,
            start_published_date="2024-01-01",
            contents={"text": {"max_characters": 1000}},
        )
        for hit in (r.results or []):
            text = (hit.text or "").strip()
            if not text:
                continue
            items.append(EvidenceItem(
                claim=f"[X 최신] {text[:500]}",
                supports=True,
                confidence=0.60,
                tier=3,
                source_url=hit.url,
                source_type="x_social_recent",
            ))
    except Exception:
        pass
    return items


async def collect_x_insights(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """X/Twitter에서 주제 관련 소셜 인사이트 수집."""
    # 전략 1: 토픽 전체 검색 + 전략 2: 최신 트렌드
    results = await asyncio.gather(
        _search_x_topic(f"{topic} insights trends", num_results=5),
        _search_x_recent(f"{topic}", num_results=5),
    )
    items = []
    for batch in results:
        items.extend(batch)

    # evidence_needed 항목별 추가 검색
    extra_tasks = []
    for need in evidence_needed:
        extra_tasks.append(_search_x_topic(f"{need} Japan", num_results=3))
    if extra_tasks:
        extra_results = await asyncio.gather(*extra_tasks)
        for batch in extra_results:
            items.extend(batch)

    # 중복 URL 제거
    seen_urls = set()
    unique = []
    for item in items:
        url = item.source_url or ""
        if url not in seen_urls:
            seen_urls.add(url)
            unique.append(item)

    return unique

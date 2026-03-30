"""경쟁사 정보 수집 — Exa deep search + 다층 전략."""
from __future__ import annotations
import asyncio, json, os, re
from src.planning.schemas import EvidenceItem
from src.planning.config import COMPETITOR_FRAMEWORK

# 경쟁사별 공식 도메인 매핑
COMPETITOR_DOMAINS: dict[str, list[str]] = {
    "Rakuten": ["rakuten.co.jp", "global.rakuten.com", "rakutenadvertising.com"],
    "Amazon Japan": ["amazon.co.jp", "aboutamazon.jp", "advertising.amazon.co.jp"],
    "Yahoo Shopping": ["shopping.yahoo.co.jp", "about.yahoo.co.jp"],
    "ZOZOTOWN": ["zozo.jp", "ir.zozo.jp"],
    "Coupang": ["coupang.com", "aboutcoupang.com"],
    "Naver": ["naver.com", "shopping.naver.com", "business.naver.com"],
    "11번가": ["11st.co.kr"],
    "Shopee": ["shopee.co.jp", "shopee.com"],
}

# IR/공식 소스 판별 키워드
TIER1_PATTERNS = ["ir.", "/ir/", "investor", "annual-report", "10-k", "有価証券", "sec.gov", "edinet"]
TIER1_DOMAINS = [".go.jp", "statista.com", "meti.go.jp", "yanoresearch.com"]


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


def _judge_tier(url: str) -> int:
    """URL 기반 Tier 판정."""
    url_lower = (url or "").lower()
    if any(p in url_lower for p in TIER1_PATTERNS):
        return 1
    if any(d in url_lower for d in TIER1_DOMAINS):
        return 1
    return 3


async def _search_competitor_multi(name: str, topic: str) -> list[EvidenceItem]:
    """경쟁사에 대해 3가지 전략으로 검색하여 최대한 많은 데이터 확보."""
    exa = _get_exa()
    if not exa:
        return []

    items = []
    domains = COMPETITOR_DOMAINS.get(name, [])

    # 전략 1: 공식 도메인에서 전략/IR 정보
    if domains:
        try:
            r = await asyncio.to_thread(
                exa.search,
                f"{name} strategy ecommerce 2024 2025",
                type="deep",
                num_results=3,
                include_domains=domains,
                contents={"text": {"max_characters": 3000}},
            )
            for hit in (r.results or []):
                tier = _judge_tier(hit.url)
                text = (hit.text or "")[:400]
                if text.strip():
                    items.append(EvidenceItem(
                        claim=f"[{name} 공식] {text}",
                        supports=True,
                        confidence={1: 0.95, 3: 0.65}[tier],
                        tier=tier,
                        source_url=hit.url,
                        source_type="exa_official",
                    ))
        except Exception:
            pass

    # 전략 2: 뉴스/기사에서 해당 경쟁사 + 주제
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"{name} {topic}",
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
                    claim=f"[{name} 뉴스] {text}",
                    supports=True,
                    confidence={1: 0.95, 3: 0.65}.get(tier, 0.65),
                    tier=tier,
                    source_url=hit.url,
                    source_type="exa_news",
                ))
    except Exception:
        pass

    # 전략 3: 리서치 보고서에서 해당 경쟁사 분석
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"{name} market analysis affiliate influencer commerce",
            type="deep",
            category="research paper",
            num_results=2,
            contents={"text": {"max_characters": 2000}},
        )
        for hit in (r.results or []):
            tier = _judge_tier(hit.url)
            text = (hit.text or "")[:400]
            if text.strip():
                items.append(EvidenceItem(
                    claim=f"[{name} 리서치] {text}",
                    supports=True,
                    confidence={1: 0.95, 3: 0.65}.get(tier, 0.65),
                    tier=min(tier, 3),
                    source_url=hit.url,
                    source_type="exa_research",
                ))
    except Exception:
        pass

    return items


async def _select_dynamic_competitors(topic: str) -> dict:
    """동적 경쟁사 선정. Exa로 관련 기업 검색."""
    exa = _get_exa()
    if not exa:
        return {"japan": [], "korea": [], "global": []}

    try:
        r = await asyncio.to_thread(
            exa.search,
            f"{topic} competitor company platform Japan Korea",
            type="deep",
            category="company",
            num_results=10,
        )
        # 결과에서 회사명 추출은 제한적이므로 빈 리스트 반환
        # → 사용자가 config에서 직접 지정하는 것이 더 정확
        return {"japan": [], "korea": [], "global": []}
    except Exception:
        return {"japan": [], "korea": [], "global": []}


async def collect_competitors(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """경쟁사 정보 수집 — 다층 검색 전략."""
    fixed = COMPETITOR_FRAMEWORK["fixed_japan"]
    dynamic = await _select_dynamic_competitors(topic)
    all_competitors = fixed + dynamic.get("japan", []) + dynamic.get("korea", []) + dynamic.get("global", [])

    all_items = []
    for comp in all_competitors:
        try:
            items = await _search_competitor_multi(comp, topic)
            if items:
                all_items.extend(items)
            else:
                all_items.append(EvidenceItem(
                    claim=f"{comp}: 검색 결과 없음",
                    supports=True, confidence=0.3, tier=4,
                    source_type="no_data",
                ))
        except Exception as e:
            all_items.append(EvidenceItem(
                claim=f"{comp}: 수집 실패 ({e})",
                supports=True, confidence=0.3, tier=4,
                source_type="error",
            ))

    return all_items

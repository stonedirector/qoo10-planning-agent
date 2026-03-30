"""Benchmark 수집 — 경쟁사 구현 사례 UX 캡처 + 기술 아키텍처 조사."""
from __future__ import annotations
import os, asyncio, json
from pathlib import Path
from src.planning.schemas import EvidenceItem

SCREENSHOT_DIR = Path(__file__).parent.parent.parent.parent / "evidence" / "benchmarks"


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


# ──────────────────────── UX 스크린샷 ────────────────────────

async def _capture_benchmark_page(url: str, name: str, label: str) -> dict | None:
    """경쟁사 서비스 페이지 스크린샷."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return None

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{name.replace(' ', '_')}_{label}.png"
    filepath = SCREENSHOT_DIR / filename

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1920, "height": 1080})
            await page.goto(url, timeout=30000, wait_until="networkidle")
            await asyncio.sleep(2)  # 동적 컨텐츠 로딩 대기
            await page.screenshot(path=str(filepath), full_page=False)
            title = await page.title()
            await browser.close()

        return {
            "name": name,
            "label": label,
            "url": url,
            "screenshot_path": str(filepath),
            "caption": title or f"{name} - {label}",
        }
    except Exception:
        return None


async def capture_benchmark_screenshots(urls: dict[str, str]) -> list[dict]:
    """벤치마크 URL들의 스크린샷 캡처.

    Args:
        urls: {"Amazon Rufus": "https://...", "Firework AI": "https://..."}
    """
    tasks = []
    for name, url in urls.items():
        tasks.append(_capture_benchmark_page(url, name, "ux"))
    if not tasks:
        return []
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, dict)]


# ──────────────────────── 구현 사례 조사 ────────────────────────

async def _search_implementation(query: str, label: str) -> list[EvidenceItem]:
    """경쟁사 구현 사례 기술 문서 검색."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            query,
            type="deep",
            num_results=5,
            contents={"text": {"max_characters": 3000}},
        )
        for hit in (r.results or []):
            text = (hit.text or "").strip()
            if not text:
                continue
            items.append(EvidenceItem(
                claim=f"[벤치마크:{label}] {text[:500]}",
                supports=True,
                confidence=0.70,
                tier=3,
                source_url=hit.url,
                source_type="benchmark_impl",
            ))
    except Exception:
        pass
    return items


async def collect_benchmark_implementations(
    competitors: list[dict],
    topic: str,
) -> list[EvidenceItem]:
    """경쟁사별 구현 사례 + UX 패턴 조사.

    Args:
        competitors: [{"name": "Amazon Rufus", "strategy": "..."}]
    """
    tasks = []
    for comp in competitors:
        name = comp.get("name", "")
        # 구현 아키텍처/기술 스택 검색
        tasks.append(_search_implementation(
            f"{name} implementation architecture technical how it works",
            f"{name}_arch",
        ))
        # UX/UI 패턴 검색
        tasks.append(_search_implementation(
            f"{name} UX UI design user experience product page",
            f"{name}_ux",
        ))

    # 일반 베스트 프랙티스
    tasks.append(_search_implementation(
        f"{topic} best practices implementation case study",
        "best_practices",
    ))

    results = await asyncio.gather(*tasks)
    items = []
    for batch in results:
        items.extend(batch)
    return items

"""경쟁사 UI 스크린샷 캡쳐 — Playwright headless browser."""
from __future__ import annotations
import os, asyncio
from pathlib import Path
from src.planning.schemas import VisualEvidence

# 스크린샷 저장 디렉토리
SCREENSHOT_DIR = Path(__file__).parent.parent.parent.parent / "evidence" / "screenshots"


async def _capture_page(url: str, competitor: str, category: str) -> VisualEvidence | None:
    """단일 URL 스크린샷 캡쳐."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return None

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{competitor.replace(' ', '_')}_{category}.png"
    filepath = SCREENSHOT_DIR / filename

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1920, "height": 1080})
            await page.goto(url, timeout=30000, wait_until="networkidle")
            await page.screenshot(path=str(filepath), full_page=False)
            title = await page.title()
            await browser.close()

        return VisualEvidence(
            competitor=competitor,
            category=category,
            url=url,
            screenshot_path=str(filepath),
            caption=title or f"{competitor} - {category}",
        )
    except Exception:
        return None


# 주요 이커머스 플랫폼 URL 매핑
KNOWN_URLS: dict[str, str] = {
    "Rakuten": "https://www.rakuten.co.jp",
    "Amazon Japan": "https://www.amazon.co.jp",
    "Yahoo Shopping": "https://shopping.yahoo.co.jp",
    "ZOZOTOWN": "https://zozo.jp",
    "Coupang": "https://www.coupang.com",
    "Naver Shopping": "https://shopping.naver.com",
    "11번가": "https://www.11st.co.kr",
    "Shopee": "https://shopee.co.jp",
    "Shein": "https://www.shein.com",
}


async def capture_screenshots(competitors: list[str], topic: str) -> list[VisualEvidence]:
    """경쟁사 서비스 페이지 스크린샷 캡쳐."""
    if not competitors:
        return []

    tasks = []
    for comp in competitors:
        url = KNOWN_URLS.get(comp)
        if url:
            tasks.append(_capture_page(url, comp, "main"))

    if not tasks:
        return []

    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, VisualEvidence)]

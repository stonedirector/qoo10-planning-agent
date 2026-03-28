"""경쟁사 UI 스크린샷 캡쳐."""
from __future__ import annotations
from src.planning.schemas import VisualEvidence


async def capture_screenshots(competitors: list[str], topic: str) -> list[VisualEvidence]:
    """경쟁사 서비스 페이지 스크린샷. 현재는 placeholder."""
    # TODO: Playwright MCP 연동
    return []

"""YouTube 자막 분석."""
from __future__ import annotations
from src.planning.schemas import EvidenceItem


async def collect_youtube_insights(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """YouTube 영상 자막에서 인사이트 추출. 현재는 placeholder."""
    # TODO: youtube-transcript MCP 연동
    return []

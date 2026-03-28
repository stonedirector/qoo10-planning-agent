"""YouTube 자막 분석 — youtube-transcript-api + Exa 검색."""
from __future__ import annotations
import os, re, asyncio
from src.planning.schemas import EvidenceItem
from src.planning.config import AGENT_MODELS


def _get_exa_client():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _find_video_ids(topic: str, max_results: int = 3) -> list[str]:
    """Exa로 관련 YouTube 영상 URL 검색 → video ID 추출."""
    exa = _get_exa_client()
    if not exa:
        return []

    try:
        result = await asyncio.to_thread(
            exa.search,
            f"{topic} site:youtube.com",
            num_results=max_results,
            use_autoprompt=True,
        )
        ids = []
        for r in result.results:
            match = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', r.url or "")
            if match:
                ids.append(match.group(1))
        return ids
    except Exception:
        return []


async def _get_transcript(video_id: str) -> str | None:
    """youtube-transcript-api로 자막 가져오기. 일본어 → 한국어 → 영어 순서."""
    from youtube_transcript_api import YouTubeTranscriptApi

    try:
        transcript_list = await asyncio.to_thread(
            YouTubeTranscriptApi.list_transcripts, video_id
        )
        # 일본어 우선, 한국어, 영어 순
        for lang in ["ja", "ko", "en"]:
            try:
                transcript = transcript_list.find_transcript([lang])
                entries = await asyncio.to_thread(transcript.fetch)
                text = " ".join(e.text for e in entries)
                return text[:2000]
            except Exception:
                continue
        # 아무 자막이나
        for transcript in transcript_list:
            entries = await asyncio.to_thread(transcript.fetch)
            text = " ".join(e.text for e in entries)
            return text[:2000]
    except Exception:
        return None


async def collect_youtube_insights(evidence_needed: list[str], topic: str) -> list[EvidenceItem]:
    """YouTube 영상 자막 수집. 요약은 Claude Code가 나중에 수행."""
    video_ids = await _find_video_ids(topic)
    if not video_ids:
        return []

    items = []
    for vid in video_ids:
        transcript = await _get_transcript(vid)
        if not transcript:
            continue
        # 자막 원문을 그대로 저장 (요약은 Claude Code가 수행)
        items.append(EvidenceItem(
            claim=transcript[:500],
            supports=True,
            confidence=0.80,
            tier=2,
            source_url=f"https://youtube.com/watch?v={vid}",
            source_type="youtube_transcript",
        ))

    return items

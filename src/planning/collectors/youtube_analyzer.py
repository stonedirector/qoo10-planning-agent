"""YouTube 자막 분석 — yt-dlp 검색 + Exa fallback + youtube-transcript-api."""
from __future__ import annotations
import os, re, asyncio, subprocess, json, shutil
from src.planning.schemas import EvidenceItem


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _find_via_ytdlp(topic: str, max_results: int = 5) -> list[str]:
    """yt-dlp ytsearch로 YouTube 영상 검색 (Exa보다 정확)."""
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        return []
    try:
        proc = await asyncio.to_thread(
            subprocess.run,
            [
                ytdlp, "--flat-playlist", "--print", "id",
                f"ytsearch{max_results}:{topic}",
            ],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return [line.strip() for line in proc.stdout.strip().split("\n") if line.strip()]
    except Exception:
        pass
    return []


async def _find_via_exa(topic: str, max_results: int = 5) -> list[str]:
    """Exa deep search로 YouTube 영상 검색 (fallback)."""
    exa = _get_exa()
    if not exa:
        return []
    try:
        r = await asyncio.to_thread(
            exa.search,
            f"{topic}",
            type="deep",
            num_results=max_results,
            include_domains=["youtube.com", "youtu.be"],
        )
        ids = []
        for hit in (r.results or []):
            match = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', hit.url or "")
            if match:
                ids.append(match.group(1))
        return ids
    except Exception:
        return []


async def _find_video_ids(topic: str, max_results: int = 5) -> list[str]:
    """yt-dlp 우선 → Exa fallback으로 영상 검색."""
    ids = await _find_via_ytdlp(topic, max_results)
    if ids:
        return ids
    return await _find_via_exa(topic, max_results)


async def _get_transcript(video_id: str) -> str | None:
    """youtube-transcript-api v1.2+로 자막 가져오기. 일본어 → 한국어 → 영어 순서."""
    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    # 언어 우선순위: ja → ko → en
    for lang in ["ja", "ko", "en"]:
        try:
            result = await asyncio.to_thread(api.fetch, video_id, languages=[lang])
            text = " ".join(s.text for s in result.snippets)
            if text.strip():
                return text[:3000]
        except Exception:
            continue
    # 아무 자막이나
    try:
        transcript_list = await asyncio.to_thread(api.list, video_id)
        for t in transcript_list:
            try:
                result = await asyncio.to_thread(api.fetch, video_id, languages=[t.language_code])
                text = " ".join(s.text for s in result.snippets)
                if text.strip():
                    return text[:3000]
            except Exception:
                continue
    except Exception:
        pass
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
        items.append(EvidenceItem(
            claim=transcript[:500],
            supports=True,
            confidence=0.80,
            tier=2,
            source_url=f"https://youtube.com/watch?v={vid}",
            source_type="youtube_transcript",
        ))

    return items

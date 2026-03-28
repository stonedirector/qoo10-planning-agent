"""Evidence Agent — 4개 수집기를 병렬 실행하여 근거 수집."""
from __future__ import annotations
import asyncio
from src.planning.state import PlanningState
from src.planning.schemas import EvidenceMatrix
from src.planning.collectors import (
    collect_competitors, collect_market_data,
    collect_youtube_insights, capture_screenshots,
)
from src.planning.config import TIMEOUTS


async def evidence_agent(state: PlanningState) -> dict:
    hypothesis = state["hypothesis"]
    evidence_needed = hypothesis.get("evidence_needed", [])
    topic = hypothesis.get("thesis", state.get("raw_input", ""))

    # 기존 evidence 보존 (additive 루프)
    existing_items = []
    if state.get("evidence_matrix") and state["evidence_matrix"].get("items"):
        existing_items = state["evidence_matrix"]["items"]

    # 4개 수집기 병렬 실행 (타임아웃 적용)
    try:
        results = await asyncio.wait_for(
            asyncio.gather(
                collect_competitors(evidence_needed, topic),
                collect_market_data(evidence_needed, topic),
                collect_youtube_insights(evidence_needed, topic),
                capture_screenshots([], topic),
                return_exceptions=True,
            ),
            timeout=TIMEOUTS["evidence_total"],
        )
    except asyncio.TimeoutError:
        results = [[], [], [], []]

    # 결과 병합
    all_items = list(existing_items)
    all_visuals = []
    for r in results:
        if isinstance(r, Exception):
            continue
        for item in r:
            if isinstance(item, dict):
                all_items.append(item)
            elif hasattr(item, "model_dump"):
                if hasattr(item, "screenshot_path"):
                    all_visuals.append(item.model_dump())
                else:
                    all_items.append(item.model_dump())

    # gaps 계산
    gaps = []
    for need in evidence_needed:
        has_high_tier = any(
            i.get("tier", 4) <= 2 and need.lower() in i.get("claim", "").lower()
            for i in all_items
        )
        if not has_high_tier:
            gaps.append(f"{need} (Tier 3~4만 존재)")

    matrix = EvidenceMatrix(items=all_items, visuals=all_visuals, gaps=gaps)

    return {
        "evidence_matrix": matrix.model_dump(),
        "screenshots": all_visuals,
    }

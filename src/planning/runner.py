"""Interactive Runner — Claude Code 세션 내에서 실행.

데이터 수집(Exa, YouTube, Playwright)은 자동,
LLM 추론은 Claude Code가 직접 수행.
"""
from __future__ import annotations
import asyncio
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.planning.state import create_initial_state, PlanningState
from src.planning.schemas import EvidenceMatrix
from src.planning.collectors import (
    collect_competitors,
    collect_market_data,
    collect_youtube_insights,
    capture_screenshots,
)
from src.planning.config import COMPETITOR_FRAMEWORK, TIMEOUTS


async def collect_all_evidence(
    evidence_needed: list[str],
    topic: str,
    competitors: list[str] | None = None,
) -> dict:
    """4개 수집기 병렬 실행. API 키 없는 수집기는 skip."""
    print(f"\n📡 데이터 수집 시작: {topic}")
    print(f"   검증 필요 항목: {evidence_needed}")

    # 경쟁사 목록 (competitors가 주어지면 사용, 아니면 빈 리스트)
    screenshot_targets = competitors or COMPETITOR_FRAMEWORK["fixed_japan"]

    results = await asyncio.gather(
        _safe_collect("경쟁사 정보", collect_competitors, evidence_needed, topic),
        _safe_collect("시장 데이터", collect_market_data, evidence_needed, topic),
        _safe_collect("YouTube 자막", collect_youtube_insights, evidence_needed, topic),
        _safe_collect("스크린샷", capture_screenshots, screenshot_targets, topic),
        return_exceptions=True,
    )

    all_items = []
    all_visuals = []
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            print(f"   ⚠️  수집기 {i} 실패: {r}")
            continue
        if not r:
            continue
        for item in r:
            if isinstance(item, dict):
                if "screenshot_path" in item:
                    all_visuals.append(item)
                else:
                    all_items.append(item)
            elif hasattr(item, "model_dump"):
                d = item.model_dump()
                if "screenshot_path" in d:
                    all_visuals.append(d)
                else:
                    all_items.append(d)

    # Tier 분포
    tier_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for item in all_items:
        tier_counts[item.get("tier", 4)] += 1

    # gaps
    gaps = []
    for need in evidence_needed:
        has_high = any(
            i.get("tier", 4) <= 2 and need.lower() in i.get("claim", "").lower()
            for i in all_items
        )
        if not has_high:
            gaps.append(f"{need} (Tier 3~4만 존재)")

    matrix = {
        "items": all_items,
        "visuals": all_visuals,
        "gaps": gaps,
    }

    print(f"\n✅ 수집 완료:")
    print(f"   총 {len(all_items)}개 항목, {len(all_visuals)}개 스크린샷")
    print(f"   Tier 분포: T1={tier_counts[1]}, T2={tier_counts[2]}, T3={tier_counts[3]}, T4={tier_counts[4]}")
    if gaps:
        print(f"   ⚠️  Gaps: {gaps}")

    return matrix


async def _safe_collect(name, func, *args):
    """수집기 안전 실행."""
    try:
        print(f"   🔍 {name} 수집 중...")
        result = await asyncio.wait_for(func(*args), timeout=TIMEOUTS["collector"])
        print(f"   ✓  {name}: {len(result)}개")
        return result
    except asyncio.TimeoutError:
        print(f"   ⏰ {name}: 타임아웃")
        return []
    except Exception as e:
        print(f"   ❌ {name}: {e}")
        return []


def save_evidence(evidence: dict, output_dir: str = "output/planning") -> str:
    """수집된 evidence를 JSON으로 저장."""
    out_path = Path(PROJECT_ROOT) / output_dir
    out_path.mkdir(parents=True, exist_ok=True)
    filepath = out_path / "evidence.json"
    filepath.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n💾 Evidence saved: {filepath}")
    return str(filepath)


def save_planning_brief(brief: dict, output_dir: str = "output/planning") -> str:
    """planning_brief.json 저장."""
    out_path = Path(PROJECT_ROOT) / output_dir
    out_path.mkdir(parents=True, exist_ok=True)
    filepath = out_path / "planning_brief.json"
    filepath.write_text(
        json.dumps(brief, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n💾 Planning brief saved: {filepath}")
    return str(filepath)


# CLI entrypoint for evidence collection only
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Evidence Collector")
    parser.add_argument("topic", help="기획 주제")
    parser.add_argument("--needs", nargs="+", default=["시장 규모", "경쟁사 현황"],
                        help="검증 필요 항목")
    parser.add_argument("--output", default="output/planning")
    args = parser.parse_args()

    evidence = asyncio.run(collect_all_evidence(args.needs, args.topic))
    save_evidence(evidence, args.output)

"""Full Pipeline Runner — Claude Code 세션 내에서 실행.

데이터 수집(Exa, YouTube, X, Playwright)은 자동,
LLM 추론은 Claude Code가 프롬프트 기반으로 수행.

사용법:
  # evidence 수집만
  python3 runner.py "토픽" --needs "keyword1" "keyword2"

  # 전체 파이프라인 (Claude Code가 각 단계 수행)
  python3 runner.py "토픽" --full-pipeline
"""
from __future__ import annotations
import asyncio
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.planning.collectors import (
    collect_competitors,
    collect_market_data,
    collect_youtube_insights,
    capture_screenshots,
    collect_x_insights,
    collect_benchmark_implementations,
    capture_benchmark_screenshots,
    collect_tech_research,
)
from src.planning.config import COMPETITOR_FRAMEWORK, TIMEOUTS, CONFIDENCE_THRESHOLDS
from src.planning.prompts import (
    HYPOTHESIS_PROMPT,
    CONTEXT_PROMPT,
    STRESS_TEST_PROMPT,
    SYNTHESIS_PROMPT,
    REVISION_PROMPT,
    IMPLEMENTATION_SPEC_PROMPT,
)

OUTPUT_DIR = PROJECT_ROOT / "output" / "planning"


# ──────────────────────── helpers ────────────────────────

def _load_profile() -> str:
    path = PROJECT_ROOT / "data" / "qoo10_context.yaml"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return "(프로필 없음)"


def _save_json(data: dict, filename: str) -> str:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filepath = OUTPUT_DIR / filename
    filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(filepath)


def _summarize_evidence(evidence: dict) -> dict:
    """evidence.json에서 프롬프트용 요약 추출."""
    items = evidence.get("items", [])
    tier_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for item in items:
        tier_counts[item.get("tier", 4)] += 1

    # T1/T2 핵심 데이터만 추출
    key_items = [i for i in items if i.get("tier", 4) <= 2]
    # T3에서 수치 포함된 것도 추가 (최대 10개)
    if len(key_items) < 10:
        t3_with_numbers = [
            i for i in items
            if i.get("tier") == 3 and any(c.isdigit() for c in i.get("claim", "")[:200])
        ]
        key_items.extend(t3_with_numbers[:10 - len(key_items)])

    key_data = "\n".join(
        f"- [{i.get('source_type', '?')}] {i.get('claim', '')[:200]}"
        for i in key_items[:15]
    )

    return {
        "count": len(items),
        "tier_dist": f"T1={tier_counts[1]}, T2={tier_counts[2]}, T3={tier_counts[3]}, T4={tier_counts[4]}",
        "key_data": key_data,
        "gaps": evidence.get("gaps", []),
    }


def _evidence_for_synthesis(evidence: dict) -> str:
    """synthesis 프롬프트용 evidence 요약 (크기 제한)."""
    items = evidence.get("items", [])
    # T1 > T2 > T3 순으로 요약
    lines = []
    for tier in [1, 2, 3]:
        tier_items = [i for i in items if i.get("tier") == tier]
        for i in tier_items[:5]:
            url = i.get("source_url", "")
            lines.append(f"[T{tier}] {i.get('claim', '')[:150]} ({url})")
    return "\n".join(lines[:20])


# ──────────────────────── evidence collection ────────────────────────

async def _safe_collect(name, func, *args):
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


async def collect_all_evidence(
    evidence_needed: list[str],
    topic: str,
    competitors: list[str] | None = None,
) -> dict:
    """5개 수집기 병렬 실행."""
    print(f"\n📡 데이터 수집 시작: {topic}")
    print(f"   검증 필요 항목: {evidence_needed}")

    screenshot_targets = competitors or COMPETITOR_FRAMEWORK["fixed_japan"]

    results = await asyncio.gather(
        _safe_collect("경쟁사 정보", collect_competitors, evidence_needed, topic),
        _safe_collect("시장 데이터", collect_market_data, evidence_needed, topic),
        _safe_collect("YouTube 자막", collect_youtube_insights, evidence_needed, topic),
        _safe_collect("X(Twitter)", collect_x_insights, evidence_needed, topic),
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

    tier_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for item in all_items:
        tier_counts[item.get("tier", 4)] += 1

    gaps = []
    for need in evidence_needed:
        has_high = any(
            i.get("tier", 4) <= 2 and need.lower() in i.get("claim", "").lower()
            for i in all_items
        )
        if not has_high:
            gaps.append(f"{need} (Tier 3~4만 존재)")

    matrix = {"items": all_items, "visuals": all_visuals, "gaps": gaps}

    print(f"\n✅ 수집 완료:")
    print(f"   총 {len(all_items)}개 항목, {len(all_visuals)}개 스크린샷")
    print(f"   Tier 분포: T1={tier_counts[1]}, T2={tier_counts[2]}, T3={tier_counts[3]}, T4={tier_counts[4]}")
    if gaps:
        print(f"   ⚠️  Gaps: {gaps}")

    return matrix


# ──────────────────────── full pipeline ────────────────────────

def run_full_pipeline(topic: str, evidence_needed: list[str] | None = None):
    """전체 파이프라인 실행 — Claude Code가 각 단계의 프롬프트에 응답.

    1. Hypothesis: 프롬프트 출력 → Claude Code 응답 → hypothesis.json 저장
    2. Evidence: 자동 수집 → evidence.json 저장
    3. Context: 프롬프트 출력 → Claude Code 응답 → context.json 저장
    4. Stress Test: 프롬프트 출력 → Claude Code 응답 → stress_test.json 저장
    5. Synthesis: 프롬프트 출력 → Claude Code 응답 → planning_brief.json 저장
    """
    profile = _load_profile()

    print("=" * 70)
    print(f"🚀 Service Planning Pipeline 시작")
    print(f"   주제: {topic}")
    print("=" * 70)

    # ── STEP 1: Hypothesis ──
    print("\n" + "─" * 70)
    print("📋 STEP 1/5: Hypothesis (SCQA 가설 수립)")
    print("─" * 70)
    print("\n아래 프롬프트에 대해 JSON으로 응답해주세요:\n")
    prompt = HYPOTHESIS_PROMPT.format(topic=topic, profile=profile)
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ Claude Code의 응답을 hypothesis.json에 저장한 후,")
    print("   다음 명령을 실행하세요:")
    print(f"   python3 src/planning/runner.py \"{topic}\" --step evidence")
    print("─" * 70)


def run_evidence_step(topic: str, evidence_needed: list[str] | None = None):
    """STEP 2: Evidence 수집 (자동)."""
    # hypothesis.json에서 evidence_needed 읽기
    hypo_path = OUTPUT_DIR / "hypothesis.json"
    if hypo_path.exists():
        hypo = json.loads(hypo_path.read_text(encoding="utf-8"))
        if not evidence_needed:
            evidence_needed = hypo.get("evidence_needed", [])

    if not evidence_needed:
        evidence_needed = ["market size", "competitor analysis"]

    print("\n" + "─" * 70)
    print("📋 STEP 2/5: Evidence (자동 수집)")
    print("─" * 70)

    evidence = asyncio.run(collect_all_evidence(evidence_needed, topic))
    _save_json(evidence, "evidence.json")
    print(f"\n💾 evidence.json 저장 완료")

    # 다음 단계 프롬프트 자동 출력
    _print_context_prompt(topic)


def _print_context_prompt(topic: str):
    """STEP 3: Context 프롬프트 출력."""
    profile = _load_profile()
    hypo_path = OUTPUT_DIR / "hypothesis.json"
    evidence_path = OUTPUT_DIR / "evidence.json"

    hypothesis = json.loads(hypo_path.read_text(encoding="utf-8")) if hypo_path.exists() else {}
    evidence = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else {}
    ev_summary = _summarize_evidence(evidence)

    print("\n" + "─" * 70)
    print("📋 STEP 3/5: Context (Qoo10 내부 역량 평가)")
    print("─" * 70)
    print("\n아래 프롬프트에 대해 JSON으로 응답해주세요:\n")

    prompt = CONTEXT_PROMPT.format(
        profile=profile,
        hypothesis=json.dumps(hypothesis, ensure_ascii=False, indent=2),
        evidence_count=ev_summary["count"],
        tier_dist=ev_summary["tier_dist"],
        key_data=ev_summary["key_data"],
    )
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ Claude Code의 응답을 context.json에 저장한 후,")
    print(f"   python3 src/planning/runner.py \"{topic}\" --step stress_test")
    print("─" * 70)


def run_stress_test_prompt(topic: str):
    """STEP 4: Stress Test 프롬프트 출력."""
    hypo = json.loads((OUTPUT_DIR / "hypothesis.json").read_text(encoding="utf-8"))
    evidence = json.loads((OUTPUT_DIR / "evidence.json").read_text(encoding="utf-8"))
    context = json.loads((OUTPUT_DIR / "context.json").read_text(encoding="utf-8"))
    ev_summary = _summarize_evidence(evidence)

    print("\n" + "─" * 70)
    print("📋 STEP 4/5: Stress Test (경영진 시뮬레이션)")
    print("─" * 70)
    print("\n아래 프롬프트에 대해 JSON으로 응답해주세요:\n")

    prompt = STRESS_TEST_PROMPT.format(
        hypothesis=json.dumps(hypo, ensure_ascii=False, indent=2),
        evidence_count=ev_summary["count"],
        tier_dist=ev_summary["tier_dist"],
        key_data=ev_summary["key_data"],
        gaps=json.dumps(ev_summary["gaps"], ensure_ascii=False),
        context=json.dumps(context, ensure_ascii=False, indent=2),
    )
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ Claude Code의 응답을 stress_test.json에 저장한 후,")
    print(f"   python3 src/planning/runner.py \"{topic}\" --step synthesis")
    print("─" * 70)


def run_synthesis_prompt(topic: str):
    """STEP 5: Synthesis 프롬프트 출력."""
    hypo = json.loads((OUTPUT_DIR / "hypothesis.json").read_text(encoding="utf-8"))
    evidence = json.loads((OUTPUT_DIR / "evidence.json").read_text(encoding="utf-8"))
    context = json.loads((OUTPUT_DIR / "context.json").read_text(encoding="utf-8"))
    stress = json.loads((OUTPUT_DIR / "stress_test.json").read_text(encoding="utf-8"))

    version = hypo.get("version", 1)
    ev_summary = _evidence_for_synthesis(evidence)

    print("\n" + "─" * 70)
    print("📋 STEP 5/5: Synthesis (최종 기획 브리프)")
    print("─" * 70)
    print("\n아래 프롬프트에 대해 JSON으로 응답해주세요:\n")

    prompt = SYNTHESIS_PROMPT.format(
        version=version,
        hypothesis=json.dumps(hypo, ensure_ascii=False, indent=2),
        evidence_count=len(evidence.get("items", [])),
        evidence_summary=ev_summary,
        context=json.dumps(context, ensure_ascii=False, indent=2),
        stress_test=json.dumps(stress, ensure_ascii=False, indent=2),
    )
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ Claude Code의 응답을 planning_brief.json에 저장하면 완료!")
    print("─" * 70)


def check_and_revise(topic: str):
    """Stress test 결과 확인 → pass/revise/stop 분기."""
    stress_path = OUTPUT_DIR / "stress_test.json"
    if not stress_path.exists():
        print("❌ stress_test.json 없음. --step stress_test 먼저 실행")
        return

    stress = json.loads(stress_path.read_text(encoding="utf-8"))
    confidence = stress.get("confidence", 0)
    decision = stress.get("decision", "stop")

    print(f"\n📊 Stress Test 결과: confidence={confidence}, decision={decision}")

    if decision == "pass" and confidence >= CONFIDENCE_THRESHOLDS["pass"]:
        print("✅ PASS — Synthesis 단계로 진행합니다.")
        run_synthesis_prompt(topic)
    elif decision == "revise_hypothesis" or (
        CONFIDENCE_THRESHOLDS["revise"] <= confidence < CONFIDENCE_THRESHOLDS["pass"]
    ):
        print("🔄 REVISE — 가설 수정이 필요합니다.")
        _print_revision_prompt(topic, stress)
    else:
        print("🛑 STOP — 이 주제는 현재 데이터로 추진하기 어렵습니다.")
        print(f"   사유: {stress.get('feedback', '(없음)')}")


def _print_revision_prompt(topic: str, stress: dict):
    """가설 수정 프롬프트 출력."""
    profile = _load_profile()
    hypo = json.loads((OUTPUT_DIR / "hypothesis.json").read_text(encoding="utf-8"))

    print("\n아래 프롬프트에 대해 수정된 가설 JSON으로 응답해주세요:\n")
    prompt = REVISION_PROMPT.format(
        feedback=stress.get("feedback", ""),
        previous_hypothesis=json.dumps(hypo, ensure_ascii=False, indent=2),
        profile=profile,
    )
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ 수정된 가설을 hypothesis.json에 저장 (version +1) 후,")
    print(f"   python3 src/planning/runner.py \"{topic}\" --step evidence")
    print("─" * 70)


# ──────────────────────── STEP 6: Benchmark & Implementation ────────────────────────

def run_benchmark_step(topic: str):
    """STEP 6a: 벤치마크 수집 (자동) + 기술 리서치 (자동)."""
    brief_path = OUTPUT_DIR / "planning_brief.json"
    if not brief_path.exists():
        print("❌ planning_brief.json 없음. synthesis 먼저 완료하세요.")
        return

    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    competitors = brief.get("competitive_landscape", {}).get("competitors", [])

    print("\n" + "─" * 70)
    print("📋 STEP 6a/6b: Benchmark & Tech Research (자동 수집)")
    print("─" * 70)

    async def _collect():
        print(f"\n🔍 벤치마크 + 기술 리서치 수집 시작...")
        results = await asyncio.gather(
            _safe_collect("경쟁사 구현 사례", collect_benchmark_implementations, competitors, topic),
            _safe_collect("기술 스택 리서치", collect_tech_research, topic, None),
            return_exceptions=True,
        )

        benchmark_items = []
        tech_items = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                print(f"   ⚠️  수집기 {i} 실패: {r}")
                continue
            if not r:
                continue
            for item in r:
                d = item.model_dump() if hasattr(item, "model_dump") else item
                if i == 0:
                    benchmark_items.append(d)
                else:
                    tech_items.append(d)

        return benchmark_items, tech_items

    benchmark_items, tech_items = asyncio.run(_collect())

    benchmark_data = {
        "benchmark_items": benchmark_items,
        "tech_items": tech_items,
    }
    _save_json(benchmark_data, "benchmark_research.json")

    print(f"\n✅ 벤치마크 수집 완료:")
    print(f"   경쟁사 구현 사례: {len(benchmark_items)}개")
    print(f"   기술 스택 리서치: {len(tech_items)}개")

    # 다음 단계 자동 출력
    _print_implementation_prompt(topic)


def _print_implementation_prompt(topic: str):
    """STEP 6b: Implementation Spec 프롬프트 출력."""
    profile = _load_profile()
    brief = json.loads((OUTPUT_DIR / "planning_brief.json").read_text(encoding="utf-8"))
    bench = json.loads((OUTPUT_DIR / "benchmark_research.json").read_text(encoding="utf-8"))

    # brief 요약
    brief_summary = json.dumps({
        "title": brief.get("title"),
        "executive_summary": brief.get("executive_summary"),
        "feasibility": brief.get("feasibility"),
        "competitive_landscape": brief.get("competitive_landscape"),
    }, ensure_ascii=False, indent=2)

    # benchmark 요약 (상위 15개)
    bench_items = bench.get("benchmark_items", [])
    benchmark_text = "\n".join(
        f"- {i.get('claim', '')[:200]}" for i in bench_items[:15]
    )

    # tech research 요약 (상위 15개)
    tech_items = bench.get("tech_items", [])
    tech_text = "\n".join(
        f"- {i.get('claim', '')[:200]}" for i in tech_items[:15]
    )

    print("\n" + "─" * 70)
    print("📋 STEP 6b: Implementation Spec (구현 사양서)")
    print("─" * 70)
    print("\n아래 프롬프트에 대해 JSON으로 응답해주세요:\n")

    prompt = IMPLEMENTATION_SPEC_PROMPT.format(
        brief_summary=brief_summary,
        benchmark_data=benchmark_text or "(벤치마크 데이터 없음)",
        tech_research=tech_text or "(기술 리서치 데이터 없음)",
        profile=profile,
    )
    print(prompt)
    print("\n" + "─" * 70)
    print("⏳ Claude Code의 응답을 implementation_spec.json에 저장하면 완료!")
    print("─" * 70)


def run_implementation_prompt(topic: str):
    """STEP 6b만 단독 실행 (벤치마크 데이터가 이미 있을 때)."""
    bench_path = OUTPUT_DIR / "benchmark_research.json"
    if not bench_path.exists():
        print("❌ benchmark_research.json 없음. --step benchmark 먼저 실행하세요.")
        return
    _print_implementation_prompt(topic)


# ──────────────────────── one-shot mode ────────────────────────

async def run_one_shot(topic: str) -> dict:
    """evidence 수집 + 프롬프트 순차 출력 (Claude Code가 중간에 응답).

    이 함수는 evidence 수집까지 자동 실행 후,
    나머지 단계 프롬프트를 한번에 모두 구성하여 반환.
    Claude Code가 각 프롬프트에 응답하여 JSON 저장.
    """
    profile = _load_profile()

    # Step 1: hypothesis 프롬프트 생성
    hypo_prompt = HYPOTHESIS_PROMPT.format(topic=topic, profile=profile)

    return {
        "step": "hypothesis",
        "prompt": hypo_prompt,
        "topic": topic,
        "instruction": "위 프롬프트에 JSON으로 응답 → hypothesis.json 저장 → evidence 수집 → context/stress_test/synthesis 순서 진행",
    }


# ──────────────────────── CLI ────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Service Planning Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  # 전체 파이프라인 시작 (STEP 1부터)
  python3 src/planning/runner.py "일본 라이브커머스" --full-pipeline

  # 특정 단계만 실행
  python3 src/planning/runner.py "토픽" --step evidence
  python3 src/planning/runner.py "토픽" --step context
  python3 src/planning/runner.py "토픽" --step stress_test
  python3 src/planning/runner.py "토픽" --step check      # pass/revise/stop 판정
  python3 src/planning/runner.py "토픽" --step synthesis

  # STEP 6: 벤치마크 + 구현 사양서
  python3 src/planning/runner.py "토픽" --step benchmark      # 벤치마크+기술 리서치 수집 → 구현 사양서 프롬프트
  python3 src/planning/runner.py "토픽" --step implementation  # 구현 사양서 프롬프트만

  # evidence 수집만 (기존 호환)
  python3 src/planning/runner.py "토픽" --needs "keyword1" "keyword2"
        """,
    )
    parser.add_argument("topic", help="기획 주제")
    parser.add_argument("--full-pipeline", action="store_true", help="전체 파이프라인 시작")
    parser.add_argument("--step", choices=["evidence", "context", "stress_test", "check", "synthesis", "benchmark", "implementation"],
                        help="특정 단계 실행")
    parser.add_argument("--needs", nargs="+", default=None, help="검증 필요 항목 (evidence 수집용)")
    parser.add_argument("--output", default="output/planning")

    args = parser.parse_args()

    if args.full_pipeline:
        run_full_pipeline(args.topic)
    elif args.step == "evidence":
        run_evidence_step(args.topic, args.needs)
    elif args.step == "context":
        _print_context_prompt(args.topic)
    elif args.step == "stress_test":
        run_stress_test_prompt(args.topic)
    elif args.step == "check":
        check_and_revise(args.topic)
    elif args.step == "synthesis":
        run_synthesis_prompt(args.topic)
    elif args.step == "benchmark":
        run_benchmark_step(args.topic)
    elif args.step == "implementation":
        run_implementation_prompt(args.topic)
    elif args.needs:
        # 기존 호환: evidence 수집만
        evidence = asyncio.run(collect_all_evidence(args.needs, args.topic))
        _save_json(evidence, "evidence.json")
    else:
        parser.print_help()

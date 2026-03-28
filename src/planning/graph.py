"""LangGraph Orchestrator — Supervisor + Blackboard 패턴."""
from __future__ import annotations
import json
from pathlib import Path
from langgraph.graph import StateGraph, END

from src.planning.state import PlanningState, create_initial_state
from src.planning.agents.hypothesis import hypothesis_agent
from src.planning.agents.evidence import evidence_agent
from src.planning.agents.context import context_agent
from src.planning.agents.stress_test import stress_test_agent
from src.planning.agents.synthesis import synthesis_agent
from src.planning.config import CONFIDENCE_THRESHOLDS


def _should_loop_or_synthesize(state: PlanningState) -> str:
    """Stress Test 결과에 따라 루프/합성/중단 결정."""
    verdict = state.get("stress_test", {}).get("verdict", {})
    decision = verdict.get("decision", "stop")
    iteration = state.get("iteration_count", 0)

    if decision == "pass":
        return "synthesis"
    elif decision == "revise_hypothesis" and iteration < state.get("max_iterations", 3):
        return "hypothesis"  # 루프
    else:
        return "synthesis"  # 최대 반복 초과 또는 stop → 부분 결과로 합성


def build_graph() -> object:
    """LangGraph 그래프 빌드."""

    async def _hypothesis(state: PlanningState) -> dict:
        result = await hypothesis_agent(state)
        result["iteration_count"] = state.get("iteration_count", 0) + 1
        return result

    async def _evidence(state: PlanningState) -> dict:
        return await evidence_agent(state)

    async def _context(state: PlanningState) -> dict:
        return await context_agent(state)

    async def _stress_test(state: PlanningState) -> dict:
        return await stress_test_agent(state)

    async def _synthesis(state: PlanningState) -> dict:
        return await synthesis_agent(state)

    graph = StateGraph(PlanningState)

    graph.add_node("hypothesis", _hypothesis)
    graph.add_node("evidence", _evidence)
    graph.add_node("context", _context)
    graph.add_node("stress_test", _stress_test)
    graph.add_node("synthesis", _synthesis)

    graph.set_entry_point("hypothesis")
    graph.add_edge("hypothesis", "evidence")
    graph.add_edge("evidence", "context")
    graph.add_edge("context", "stress_test")
    graph.add_conditional_edges("stress_test", _should_loop_or_synthesize, {
        "synthesis": "synthesis",
        "hypothesis": "hypothesis",
    })
    graph.add_edge("synthesis", END)

    return graph.compile()


async def run_planning(input_type: str, raw_input: str, output_dir: str | None = None) -> dict:
    """기획 파이프라인 실행."""
    state = create_initial_state(input_type, raw_input)
    graph = build_graph()
    final_state = await graph.ainvoke(state)

    # 결과 저장
    if output_dir and final_state.get("planning_brief"):
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        brief_path = out_path / "planning_brief.json"
        brief_path.write_text(
            json.dumps(final_state["planning_brief"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Planning brief saved: {brief_path}")

    return final_state

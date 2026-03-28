"""PlanningState — LangGraph Blackboard."""
from __future__ import annotations
from typing import Any, TypedDict


class PlanningState(TypedDict, total=False):
    # Input
    input_type: str  # "new_idea" | "directive" | "competitive_signal"
    raw_input: str

    # Hypothesis (iteratively refined)
    hypothesis: dict | None
    hypothesis_version: int
    hypothesis_history: list[dict]

    # Evidence
    evidence_matrix: dict | None
    screenshots: list[dict]

    # Context
    context: dict | None

    # Stress Test
    stress_test: dict | None

    # Synthesis
    planning_brief: dict | None

    # Control
    iteration_count: int
    max_iterations: int
    error: str | None


def create_initial_state(input_type: str, raw_input: str) -> PlanningState:
    return PlanningState(
        input_type=input_type,
        raw_input=raw_input,
        hypothesis=None,
        hypothesis_version=0,
        hypothesis_history=[],
        evidence_matrix=None,
        screenshots=[],
        context=None,
        stress_test=None,
        planning_brief=None,
        iteration_count=0,
        max_iterations=3,
        error=None,
    )

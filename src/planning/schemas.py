"""Service Planning Agent Pydantic 스키마."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class SCQA(BaseModel):
    situation: str
    complication: str
    question: str
    answer: str


class Hypothesis(BaseModel):
    thesis: str
    scqa: SCQA
    key_assumptions: list[str]
    evidence_needed: list[str] = Field(min_length=1)
    version: int = 1


class EvidenceItem(BaseModel):
    claim: str
    supports: bool
    confidence: float = Field(ge=0.0, le=1.0)
    tier: Literal[1, 2, 3, 4]
    source_url: str | None = None
    source_type: str | None = None


class VisualEvidence(BaseModel):
    competitor: str
    category: str
    url: str
    screenshot_path: str
    caption: str
    annotations: list[str] = []


class EvidenceMatrix(BaseModel):
    items: list[EvidenceItem] = []
    visuals: list[VisualEvidence] = []
    gaps: list[str] = []

    @property
    def supporting_count(self) -> int:
        return sum(1 for i in self.items if i.supports)

    @property
    def opposing_count(self) -> int:
        return sum(1 for i in self.items if not i.supports)

    @property
    def avg_confidence(self) -> float:
        if not self.items:
            return 0.0
        return sum(i.confidence for i in self.items) / len(self.items)


class ContextResult(BaseModel):
    strategic_fit: float = Field(ge=1.0, le=5.0)
    strategic_reasoning: str = ""
    capability_fit: float = Field(ge=1.0, le=5.0)
    can_do: list[str] = []
    need_to_build: list[str] = []
    timing_urgency: Literal["low", "medium", "high"]
    timing_reasoning: str = ""
    opportunity_cost: list[str] = []


class ExecutiveQuestion(BaseModel):
    role: Literal["CEO", "CFO", "COO"]
    question: str
    prepared_answer: str
    answer_strength: Literal["strong", "medium", "weak"]


class StressTestVerdict(BaseModel):
    confidence: float = Field(ge=0.0, le=1.0)
    decision: Literal["pass", "revise_hypothesis", "stop"]
    feedback: str
    executive_questions: list[ExecutiveQuestion] = []
    vulnerabilities: list[dict] = []


class PlanningBrief(BaseModel):
    title: str
    confidence: float = Field(ge=0.0, le=1.0)
    iteration_count: int = 1
    executive_summary: dict
    scqa: SCQA
    key_arguments: list[dict] = []
    competitive_landscape: dict = {}
    feasibility: dict = {}
    risks_and_answers: list[dict] = []
    evidence_quality: dict = {}

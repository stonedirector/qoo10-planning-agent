import pytest
from src.planning.schemas import (
    SCQA, Hypothesis, EvidenceItem, VisualEvidence,
    EvidenceMatrix, ContextResult, StressTestVerdict,
    ExecutiveQuestion, PlanningBrief,
)


def test_hypothesis_requires_evidence_needed():
    with pytest.raises(Exception):
        Hypothesis(
            thesis="test",
            scqa=SCQA(situation="s", complication="c", question="q", answer="a"),
            key_assumptions=["a"],
            evidence_needed=[],
            version=1,
        )


def test_hypothesis_valid():
    h = Hypothesis(
        thesis="Qoo10 인플루언서 플랫폼",
        scqa=SCQA(situation="s", complication="c", question="q", answer="a"),
        key_assumptions=["가정1"],
        evidence_needed=["시장 규모"],
        version=1,
    )
    assert h.version == 1
    assert len(h.evidence_needed) == 1


def test_evidence_item_confidence_range():
    with pytest.raises(Exception):
        EvidenceItem(claim="test", supports=True, confidence=1.5, tier=1)


def test_evidence_item_valid():
    e = EvidenceItem(claim="시장 ¥860억", supports=True, confidence=0.92, tier=1,
                     source_url="https://example.com")
    assert e.tier == 1


def test_stress_test_verdict_decision_values():
    v = StressTestVerdict(confidence=0.75, decision="pass", feedback="ok")
    assert v.decision == "pass"

    with pytest.raises(Exception):
        StressTestVerdict(confidence=0.5, decision="invalid", feedback="x")


def test_planning_brief_minimal():
    brief = PlanningBrief(
        title="Q-connect",
        confidence=0.75,
        iteration_count=1,
        executive_summary={"one_line": "test", "ask": "승인", "decision_type": "go_no_go"},
        scqa=SCQA(situation="s", complication="c", question="q", answer="a"),
        key_arguments=[],
        risks_and_answers=[],
    )
    assert brief.confidence == 0.75

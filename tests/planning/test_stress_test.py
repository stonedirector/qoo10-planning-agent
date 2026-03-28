import json, pytest
from unittest.mock import patch
from src.planning.agents.stress_test import stress_test_agent
from src.planning.state import create_initial_state


@pytest.mark.asyncio
async def test_stress_test_returns_verdict():
    state = create_initial_state("new_idea", "test")
    state["hypothesis"] = {
        "thesis": "test", "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"},
        "key_assumptions": ["a"], "evidence_needed": ["e"], "version": 1,
    }
    state["evidence_matrix"] = {"items": [{"claim": "data", "supports": True, "confidence": 0.8, "tier": 2}], "gaps": []}
    state["context"] = {"strategic_fit": 4.0, "capability_fit": 3.5, "timing_urgency": "high"}

    fake = json.dumps({
        "confidence": 0.75, "decision": "pass", "feedback": "ok",
        "executive_questions": [{"role": "CEO", "question": "왜?", "prepared_answer": "답변", "answer_strength": "strong"}],
        "vulnerabilities": [],
    })

    with patch("src.planning.agents.stress_test._call_llm", return_value=fake):
        result = await stress_test_agent(state)

    assert result["stress_test"]["verdict"]["decision"] == "pass"
    assert result["stress_test"]["verdict"]["confidence"] >= 0.0

import json, pytest
from unittest.mock import patch
from src.planning.agents.synthesis import synthesis_agent
from src.planning.state import create_initial_state


@pytest.mark.asyncio
async def test_synthesis_produces_brief():
    state = create_initial_state("new_idea", "인플루언서 플랫폼")
    state["hypothesis"] = {"thesis": "GMV 5% 성장", "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"}, "key_assumptions": [], "evidence_needed": ["x"], "version": 2}
    state["evidence_matrix"] = {"items": [{"claim": "시장 860억", "supports": True, "confidence": 0.8, "tier": 2}], "gaps": []}
    state["context"] = {"strategic_fit": 4.5, "capability_fit": 3.5, "timing_urgency": "high"}
    state["stress_test"] = {"verdict": {"confidence": 0.75, "decision": "pass", "feedback": "ok", "executive_questions": [], "vulnerabilities": []}}
    state["hypothesis_version"] = 2
    state["iteration_count"] = 1

    fake = json.dumps({
        "title": "Q-connect",
        "executive_summary": {"one_line": "GMV 5% 성장", "ask": "MVP 승인", "decision_type": "go_no_go"},
        "key_arguments": [{"argument": "왜 지금", "evidence": []}],
        "competitive_landscape": {},
        "feasibility": {},
        "risks_and_answers": [],
        "evidence_quality": {},
    })

    with patch("src.planning.agents.synthesis._call_llm", return_value=fake):
        result = await synthesis_agent(state)

    assert result["planning_brief"] is not None
    assert result["planning_brief"]["title"] == "Q-connect"

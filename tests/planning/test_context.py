import json, pytest
from unittest.mock import patch
from src.planning.agents.context import context_agent
from src.planning.state import create_initial_state


@pytest.mark.asyncio
async def test_context_agent_evaluates_fit():
    state = create_initial_state("new_idea", "인플루언서 플랫폼")
    state["hypothesis"] = {
        "thesis": "인플루언서 플랫폼 구축",
        "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"},
        "key_assumptions": [], "evidence_needed": ["x"], "version": 1,
    }

    fake = json.dumps({
        "strategic_fit": 4.5, "strategic_reasoning": "뷰티 강화 전략과 일치",
        "capability_fit": 3.5, "can_do": ["트래킹"], "need_to_build": ["추천엔진"],
        "timing_urgency": "high", "timing_reasoning": "경쟁사 선점 중",
        "opportunity_cost": ["모바일 개선 지연"],
    })

    with patch("src.planning.agents.context._call_llm", return_value=fake):
        result = await context_agent(state)

    assert result["context"]["strategic_fit"] >= 1.0
    assert result["context"]["timing_urgency"] in ("low", "medium", "high")

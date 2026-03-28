"""E2E 통합 테스트 — 모킹된 LLM으로 전체 파이프라인 실행."""
import json, pytest
from unittest.mock import patch, AsyncMock
from src.planning.graph import run_planning


def _make_fixed_mock(response_text: str):
    """항상 동일한 응답을 반환하는 mock."""
    async def mock_call(prompt: str) -> str:
        return response_text
    return mock_call


@pytest.mark.asyncio
async def test_full_pipeline_produces_brief():
    hypothesis_resp = json.dumps({
        "thesis": "테스트 가설",
        "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"},
        "key_assumptions": ["가정"], "evidence_needed": ["근거"],
    })
    context_resp = json.dumps({
        "strategic_fit": 4.0, "strategic_reasoning": "r", "capability_fit": 3.5,
        "can_do": [], "need_to_build": [], "timing_urgency": "high",
        "timing_reasoning": "r", "opportunity_cost": [],
    })
    stress_test_resp = json.dumps({
        "confidence": 0.8, "decision": "pass", "feedback": "ok",
        "executive_questions": [], "vulnerabilities": [],
    })
    synthesis_resp = json.dumps({
        "title": "테스트 기획",
        "executive_summary": {"one_line": "요약", "ask": "승인", "decision_type": "go_no_go"},
        "key_arguments": [], "competitive_landscape": {}, "feasibility": {},
        "risks_and_answers": [], "evidence_quality": {},
    })

    with patch("src.planning.agents.hypothesis._call_llm", side_effect=_make_fixed_mock(hypothesis_resp)), \
         patch("src.planning.agents.context._call_llm", side_effect=_make_fixed_mock(context_resp)), \
         patch("src.planning.agents.stress_test._call_llm", side_effect=_make_fixed_mock(stress_test_resp)), \
         patch("src.planning.agents.synthesis._call_llm", side_effect=_make_fixed_mock(synthesis_resp)), \
         patch("src.planning.collectors.competitor_scanner._select_dynamic_competitors",
               return_value={"japan": [], "korea": [], "global": []}), \
         patch("src.planning.collectors.competitor_scanner._search_competitor",
               return_value=None), \
         patch("src.planning.collectors.market_data._search_for_evidence",
               return_value=None):
        result = await run_planning("new_idea", "테스트 기획")

    assert result.get("planning_brief") is not None
    assert result["planning_brief"]["title"] == "테스트 기획"

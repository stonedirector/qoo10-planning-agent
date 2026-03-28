import json
import pytest
from unittest.mock import AsyncMock, patch
from src.planning.agents.hypothesis import hypothesis_agent
from src.planning.state import create_initial_state


@pytest.mark.asyncio
async def test_hypothesis_agent_creates_hypothesis():
    fake_response = json.dumps({
        "thesis": "Qoo10 인플루언서 플랫폼 구축으로 GMV 5% 성장",
        "scqa": {
            "situation": "시장 성장 중",
            "complication": "경쟁사 선점",
            "question": "어떻게 진입?",
            "answer": "뷰티 특화 CPS"
        },
        "key_assumptions": ["인플루언서 참여 의향"],
        "evidence_needed": ["시장 규모"],
    })

    with patch("src.planning.agents.hypothesis._call_llm", return_value=fake_response):
        state = create_initial_state("new_idea", "인플루언서 커머스 플랫폼")
        result = await hypothesis_agent(state)

    assert result["hypothesis"] is not None
    assert result["hypothesis"]["thesis"] is not None
    assert result["hypothesis_version"] == 1
    assert len(result["hypothesis"]["evidence_needed"]) >= 1


@pytest.mark.asyncio
async def test_hypothesis_agent_revision_increments_version():
    fake_response = json.dumps({
        "thesis": "수정된 가설",
        "scqa": {"situation": "s", "complication": "c", "question": "q", "answer": "a"},
        "key_assumptions": ["수정된 가정"],
        "evidence_needed": ["추가 근거"],
    })

    with patch("src.planning.agents.hypothesis._call_llm", return_value=fake_response):
        state = create_initial_state("new_idea", "테스트")
        state["hypothesis_version"] = 1
        state["hypothesis"] = {"thesis": "이전 가설"}
        state["stress_test"] = {"verdict": {"feedback": "BEP 근거 약함"}}
        result = await hypothesis_agent(state)

    assert result["hypothesis_version"] == 2

import pytest
from unittest.mock import AsyncMock, patch
from src.planning.agents.evidence import evidence_agent
from src.planning.state import create_initial_state


@pytest.mark.asyncio
async def test_evidence_agent_populates_matrix():
    state = create_initial_state("new_idea", "인플루언서 플랫폼")
    state["hypothesis"] = {
        "thesis": "test",
        "evidence_needed": ["시장 규모", "경쟁사 현황"],
        "scqa": {"situation": "", "complication": "", "question": "", "answer": ""},
        "key_assumptions": [],
        "version": 1,
    }

    mock_items = [
        {"claim": "시장 ¥860억", "supports": True, "confidence": 0.65, "tier": 3}
    ]
    with patch("src.planning.agents.evidence.collect_competitors", return_value=mock_items), \
         patch("src.planning.agents.evidence.collect_market_data", return_value=mock_items), \
         patch("src.planning.agents.evidence.collect_youtube_insights", return_value=[]), \
         patch("src.planning.agents.evidence.capture_screenshots", return_value=[]):
        result = await evidence_agent(state)

    assert result["evidence_matrix"] is not None
    assert len(result["evidence_matrix"]["items"]) >= 1

import pytest
from unittest.mock import AsyncMock, patch


@pytest.fixture
def mock_llm_response():
    """LLM 응답을 모킹하는 헬퍼."""
    def _mock(response_text: str):
        mock = AsyncMock()
        mock.ainvoke.return_value.content = response_text
        return mock
    return _mock

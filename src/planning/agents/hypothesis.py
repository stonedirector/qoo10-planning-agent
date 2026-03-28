"""Hypothesis Agent — 입력을 SCQA 가설로 변환."""
from __future__ import annotations
import json
import os
from src.planning.state import PlanningState
from src.planning.schemas import Hypothesis
from src.planning.config import AGENT_MODELS


SYSTEM_PROMPT = """당신은 Qoo10 Japan의 서비스 기획 전문가입니다.
입력을 받아 SCQA 구조의 가설로 변환합니다.

SCQA 구조:
- Situation: 현재 시장/업계 상황 (공감대 형성)
- Complication: 위협/기회/문제 (긴장감)
- Question: 전략적 질문 (핵심 의사결정)
- Answer: 제안하는 해결책

반드시 아래 JSON 형식으로 응답하세요:
{
  "thesis": "한 문장 가설",
  "scqa": {"situation": "", "complication": "", "question": "", "answer": ""},
  "key_assumptions": ["가정1", "가정2"],
  "evidence_needed": ["검증 필요한 항목1", "검증 필요한 항목2"]
}"""

REVISION_PROMPT = """이전 가설이 스트레스 테스트에서 다음 피드백을 받았습니다:
{feedback}

이전 가설:
{previous_hypothesis}

피드백을 반영하여 가설을 수정하세요. 동일한 JSON 형식으로 응답하세요."""


async def _call_llm(prompt: str) -> str:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["hypothesis"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=4096,
        temperature=0.3,
    )
    response = await llm.ainvoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return response.content


async def hypothesis_agent(state: PlanningState) -> dict:
    is_revision = state.get("hypothesis_version", 0) > 0 and state.get("stress_test")
    version = state.get("hypothesis_version", 0)

    if is_revision:
        feedback = state["stress_test"].get("verdict", {}).get("feedback", "")
        prompt = REVISION_PROMPT.format(
            feedback=feedback,
            previous_hypothesis=json.dumps(state["hypothesis"], ensure_ascii=False),
        )
    else:
        prompt = f"입력 유형: {state['input_type']}\n내용: {state['raw_input']}"

    response = await _call_llm(prompt)

    # JSON 파싱
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', response)
        data = json.loads(match.group()) if match else {}

    # Pydantic 검증
    hypothesis = Hypothesis(**data)
    h_dict = hypothesis.model_dump()

    # 이력 관리
    history = list(state.get("hypothesis_history", []))
    if state.get("hypothesis"):
        history.append(state["hypothesis"])

    return {
        "hypothesis": h_dict,
        "hypothesis_version": version + 1,
        "hypothesis_history": history,
    }

"""Context Agent — Qoo10 내부 맥락에서 가설 평가."""
from __future__ import annotations
import json, os
from pathlib import Path
import yaml
from src.planning.state import PlanningState
from src.planning.schemas import ContextResult
from src.planning.config import AGENT_MODELS

PROFILE_PATH = Path(__file__).parent.parent.parent.parent / "data" / "qoo10_context.yaml"

SYSTEM_PROMPT = """당신은 Qoo10 Japan 내부 전략 평가 전문가입니다.
가설을 Qoo10의 전략/역량/제약 맥락에서 평가합니다.

반드시 아래 JSON으로 응답:
{
  "strategic_fit": 1.0~5.0,
  "strategic_reasoning": "이유",
  "capability_fit": 1.0~5.0,
  "can_do": ["가능한 것"],
  "need_to_build": ["필요한 것"],
  "timing_urgency": "low|medium|high",
  "timing_reasoning": "이유",
  "opportunity_cost": ["트레이드오프"]
}"""


def _load_profile() -> str:
    if PROFILE_PATH.exists():
        return PROFILE_PATH.read_text(encoding="utf-8")
    return "프로필 없음"


async def _call_llm(prompt: str) -> str:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["context"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=2048, temperature=0.2,
    )
    response = await llm.ainvoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return response.content


async def context_agent(state: PlanningState) -> dict:
    profile = _load_profile()
    hypothesis = json.dumps(state["hypothesis"], ensure_ascii=False)
    evidence = json.dumps(state.get("evidence_matrix", {}), ensure_ascii=False)[:3000]

    prompt = f"""## Qoo10 프로필
{profile}

## 평가 대상 가설
{hypothesis}

## 수집된 근거 (요약)
{evidence}

위 가설을 Qoo10 맥락에서 평가하세요."""

    response = await _call_llm(prompt)

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', response)
        data = json.loads(match.group()) if match else {}

    result = ContextResult(**data)
    return {"context": result.model_dump()}

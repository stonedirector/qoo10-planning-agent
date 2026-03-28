"""Stress Test Agent — 경영진 시뮬레이션."""
from __future__ import annotations
import json, os
from src.planning.state import PlanningState
from src.planning.schemas import StressTestVerdict
from src.planning.config import AGENT_MODELS

SYSTEM_PROMPT = """당신은 Qoo10 경영진(CEO, CFO, COO)의 관점에서 서비스 기획을 검증하는 전문가입니다.

가설, 근거, 맥락을 종합 평가하여:
1. 각 경영진 관점의 예상 질문 + 답변 준비
2. 취약점 식별
3. 전체 신뢰도 판정

JSON 응답:
{
  "confidence": 0.0~1.0,
  "decision": "pass|revise_hypothesis|stop",
  "feedback": "종합 피드백",
  "executive_questions": [{"role": "CEO|CFO|COO", "question": "", "prepared_answer": "", "answer_strength": "strong|medium|weak"}],
  "vulnerabilities": [{"issue": "", "severity": "high|medium|low", "fix": ""}]
}

판정 기준:
- 근거의 Tier 분포 (Tier 4 비율 높으면 감점)
- gaps 존재 여부
- context의 strategic_fit/capability_fit 점수
- key_assumptions의 검증 수준"""


async def _call_llm(prompt: str) -> str:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["stress_test"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=4096, temperature=0.3,
    )
    response = await llm.ainvoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return response.content


async def stress_test_agent(state: PlanningState) -> dict:
    prompt = f"""## 가설
{json.dumps(state['hypothesis'], ensure_ascii=False)}

## 수집된 근거
{json.dumps(state.get('evidence_matrix', {}), ensure_ascii=False)[:4000]}

## Qoo10 맥락
{json.dumps(state.get('context', {}), ensure_ascii=False)}

위 내용을 경영진 관점에서 스트레스 테스트하세요."""

    response = await _call_llm(prompt)

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', response)
        data = json.loads(match.group()) if match else {"confidence": 0.3, "decision": "stop", "feedback": "파싱 실패"}

    verdict = StressTestVerdict(**data)
    return {"stress_test": {"verdict": verdict.model_dump()}}

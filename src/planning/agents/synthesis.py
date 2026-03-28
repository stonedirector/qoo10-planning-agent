"""Synthesis Agent — SCQA + 피라미드 원칙으로 최종 브리프 생성."""
from __future__ import annotations
import json, os
from src.planning.state import PlanningState
from src.planning.schemas import PlanningBrief
from src.planning.config import AGENT_MODELS

SYSTEM_PROMPT = """당신은 McKinsey 스타일의 서비스 기획 브리프 작성 전문가입니다.

SCQA + 피라미드 원칙으로 경영진 설득용 기획 브리프를 작성합니다.

논증 구조:
- Governing Thought (핵심 제안)
  - Key Line 1: 왜 지금? (시장 근거 + 타이밍)
  - Key Line 2: 왜 우리? (Qoo10 역량 + 차별화)
  - Key Line 3: 왜 이것? (솔루션 적합성 + 리스크 대비)

JSON 응답:
{
  "title": "기획 제목",
  "executive_summary": {"one_line": "한줄 요약", "ask": "요청 사항", "decision_type": "go_no_go|budget_approval|priority_change"},
  "key_arguments": [{"argument": "논거", "evidence": [{"claim": "근거", "tier": 1}], "visual": "스크린샷 경로 (있으면)"}],
  "competitive_landscape": {"competitors": [], "positioning": "포지셔닝"},
  "feasibility": {"strategic_fit": 4.5, "capability_fit": 3.5, "timing_urgency": "high", "mvp_scope": [], "timeline": ""},
  "risks_and_answers": [{"question": "예상 질문", "answer": "준비된 답변", "confidence": "strong|medium|weak"}],
  "evidence_quality": {"tier_1_count": 0, "tier_2_count": 0, "tier_3_count": 0, "tier_4_count": 0, "gaps": []}
}"""


async def _call_llm(prompt: str) -> str:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(
        model=AGENT_MODELS["synthesis"],
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        max_tokens=8192, temperature=0.3,
    )
    response = await llm.ainvoke([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ])
    return response.content


async def synthesis_agent(state: PlanningState) -> dict:
    prompt = f"""## 가설 (v{state.get('hypothesis_version', 1)})
{json.dumps(state['hypothesis'], ensure_ascii=False)}

## 수집된 근거
{json.dumps(state.get('evidence_matrix', {}), ensure_ascii=False)[:5000]}

## Qoo10 맥락
{json.dumps(state.get('context', {}), ensure_ascii=False)}

## 스트레스 테스트 결과
{json.dumps(state.get('stress_test', {}), ensure_ascii=False)}

위 내용을 종합하여 경영진 설득용 기획 브리프를 작성하세요."""

    response = await _call_llm(prompt)

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', response)
        data = json.loads(match.group()) if match else {}

    confidence = state.get("stress_test", {}).get("verdict", {}).get("confidence", 0.5)
    iteration = state.get("iteration_count", 1)

    brief = PlanningBrief(
        title=data.get("title", state["hypothesis"]["thesis"][:50]),
        confidence=confidence,
        iteration_count=iteration,
        executive_summary=data.get("executive_summary", {}),
        scqa=state["hypothesis"]["scqa"],
        key_arguments=data.get("key_arguments", []),
        competitive_landscape=data.get("competitive_landscape", {}),
        feasibility=data.get("feasibility", {}),
        risks_and_answers=data.get("risks_and_answers", []),
        evidence_quality=data.get("evidence_quality", {}),
    )

    return {"planning_brief": brief.model_dump()}

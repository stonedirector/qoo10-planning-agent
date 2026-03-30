"""파이프라인 각 단계의 프롬프트 템플릿."""
from __future__ import annotations

HYPOTHESIS_PROMPT = """당신은 Qoo10 Japan의 서비스 기획 전문가입니다.
아래 주제에 대해 SCQA 구조의 가설을 수립하세요.

## 주제
{topic}

## Qoo10 프로필
{profile}

## SCQA 구조
- Situation: 현재 시장/업계 상황 (공감대 형성, 구체적 수치 포함)
- Complication: 위협/기회/문제 (긴장감, 경쟁사 동향)
- Question: 전략적 질문 (핵심 의사결정)
- Answer: 제안하는 해결책 (구체적, 단계적)

## 응답 규칙
- 반드시 아래 JSON 형식으로만 응답
- 한국어로 작성
- evidence_needed는 영어로 (Exa 검색에 사용)
- key_assumptions는 검증 가능한 구체적 가정

```json
{{
  "thesis": "한 문장 가설",
  "scqa": {{
    "situation": "시장 상황 (수치 포함)",
    "complication": "위협/기회 (경쟁사 구체적 언급)",
    "question": "전략적 질문",
    "answer": "제안 해결책 (3단계)"
  }},
  "key_assumptions": ["가정1", "가정2", "가정3", "가정4", "가정5"],
  "evidence_needed": ["market data keyword 1", "market data keyword 2", "market data keyword 3"]
}}
```"""

CONTEXT_PROMPT = """당신은 Qoo10 Japan 내부 전략 평가 전문가입니다.
가설을 Qoo10의 전략/역량/제약 맥락에서 평가하세요.

## Qoo10 프로필
{profile}

## 평가 대상 가설
{hypothesis}

## 수집된 근거 요약
- 총 {evidence_count}개 항목
- Tier 분포: {tier_dist}
- 핵심 데이터: {key_data}

## 응답 규칙
- 반드시 아래 JSON 형식으로만 응답
- strategic_fit/capability_fit은 1.0~5.0
- 구체적 근거를 들어 평가

```json
{{
  "strategic_fit": 4.5,
  "strategic_reasoning": "전략적 정합도 평가 이유",
  "capability_fit": 3.0,
  "can_do": ["기존 보유 역량1", "역량2"],
  "need_to_build": ["필요한 역량1", "역량2"],
  "timing_urgency": "low|medium|high",
  "timing_reasoning": "타이밍 긴급도 이유 (경쟁사 동향 기반)",
  "opportunity_cost": ["기회비용1", "기회비용2"]
}}
```"""

STRESS_TEST_PROMPT = """당신은 Qoo10 경영진(CEO, CFO, COO)의 관점에서 서비스 기획을 검증합니다.

## 가설
{hypothesis}

## 수집된 근거 요약
- 총 {evidence_count}개 항목, Tier 분포: {tier_dist}
- 핵심 데이터: {key_data}
- 갭: {gaps}

## Qoo10 맥락 평가
{context}

## 판정 기준
- confidence ≥ 0.7 → pass (다음 단계로)
- 0.4 ≤ confidence < 0.7 → revise_hypothesis (가설 수정)
- confidence < 0.4 → stop (중단)

## 응답 규칙
- CEO: 전략적 비전, 시장 포지셔닝 관점 (2개 질문)
- CFO: 투자 대비 ROI, 재무 영향 관점 (2개 질문)
- COO: 실행 가능성, 리소스, 리스크 관점 (2개 질문)
- 반드시 아래 JSON 형식으로만 응답

```json
{{
  "confidence": 0.75,
  "decision": "pass",
  "feedback": "종합 평가 피드백",
  "executive_questions": [
    {{
      "role": "CEO",
      "question": "예상 질문",
      "prepared_answer": "준비된 답변 (구체적 수치 포함)",
      "answer_strength": "strong|medium|weak"
    }}
  ],
  "vulnerabilities": [
    {{
      "area": "취약 영역",
      "severity": "high|medium|low",
      "description": "설명",
      "mitigation": "완화 방안"
    }}
  ]
}}
```"""

SYNTHESIS_PROMPT = """당신은 McKinsey 스타일의 서비스 기획 브리프 작성 전문가입니다.

## 가설 (v{version})
{hypothesis}

## 수집된 근거 (총 {evidence_count}개)
{evidence_summary}

## Qoo10 맥락
{context}

## 스트레스 테스트 결과
{stress_test}

## 작성 규칙
논증 구조 (피라미드 원칙):
- Governing Thought: 핵심 제안 (한 문장)
- Key Line 1: 왜 지금? (시장 + 타이밍 근거)
- Key Line 2: 왜 우리? (Qoo10 역량 + 차별화)
- Key Line 3: 왜 이것? (솔루션 적합성 + 리스크 관리)

```json
{{
  "title": "기획 제목",
  "confidence": 0.75,
  "iteration_count": 1,
  "executive_summary": {{
    "one_line": "한줄 요약",
    "why_now": "왜 지금 (시장 수치 포함)",
    "why_us": "왜 우리 (차별화 포인트)",
    "why_this": "왜 이것 (솔루션 + ROI)"
  }},
  "scqa": {{"situation": "", "complication": "", "question": "", "answer": ""}},
  "key_arguments": [
    {{
      "argument": "논거",
      "evidence_summary": "근거 요약 (출처+수치)",
      "evidence_tier": "T1/T2/T3 출처",
      "confidence": 0.85
    }}
  ],
  "competitive_landscape": {{
    "summary": "경쟁 환경 요약",
    "competitors": [
      {{"name": "", "strategy": "", "strength": "", "weakness": ""}}
    ],
    "qoo10_positioning": "Qoo10 포지셔닝"
  }},
  "feasibility": {{
    "strategic_fit": 4.5,
    "capability_fit": 3.0,
    "timing_urgency": "high",
    "implementation_phases": [
      {{"phase": 1, "name": "", "duration": "", "scope": ""}}
    ]
  }},
  "risks_and_answers": [
    {{"risk": "", "severity": "medium", "answer": "", "executive": "CEO"}}
  ],
  "evidence_quality": {{
    "total_items": 60,
    "tier_distribution": {{"T1": 15, "T2": 5, "T3": 40, "T4": 0}},
    "sources": ["출처1", "출처2"],
    "avg_confidence": 0.72,
    "gaps": ["갭1"]
  }}
}}
```"""

IMPLEMENTATION_SPEC_PROMPT = """당신은 시니어 솔루션 아키텍트입니다.
Planning Brief와 벤치마크/기술 리서치 결과를 종합하여, 구체적인 구현 사양서를 작성하세요.

## Planning Brief 요약
{brief_summary}

## 경쟁사 벤치마크 분석 (구현 사례)
{benchmark_data}

## 기술 스택 리서치
{tech_research}

## Qoo10 프로필
{profile}

## 작성 규칙
- 구체적인 기술 선택지를 비교하고 추천안을 제시
- 비용 시뮬레이션은 실제 가격 데이터 기반
- UX 패턴은 경쟁사 벤치마크 근거
- 아키텍처는 다이어그램으로 설명할 수 있는 수준
- 반드시 아래 JSON 형식으로만 응답

```json
{{
  "title": "구현 사양서 제목",
  "architecture": {{
    "pattern": "아키텍처 패턴명 (예: RAG with reranking)",
    "description": "아키텍처 개요 (2-3문장)",
    "diagram_text": "텍스트 기반 아키텍처 다이어그램 (ASCII 또는 Mermaid)",
    "components": [
      {{
        "name": "컴포넌트명",
        "role": "역할",
        "technology": "추천 기술",
        "alternatives": ["대안1", "대안2"],
        "reason": "선택 이유"
      }}
    ]
  }},
  "tech_stack": {{
    "llm": {{
      "recommended": "추천 모델",
      "reason": "선택 이유 (비용, 일본어 성능, 레이턴시)",
      "alternatives": [
        {{"name": "대안 모델", "pros": "장점", "cons": "단점", "cost_per_query": "쿼리당 비용"}}
      ],
      "estimated_cost_monthly": "월 예상 비용 (트래픽 가정 포함)"
    }},
    "vector_db": {{
      "recommended": "추천 벡터 DB",
      "reason": "선택 이유",
      "alternatives": [{{"name": "", "pros": "", "cons": ""}}]
    }},
    "framework": {{
      "recommended": "추천 프레임워크 (LangChain/LlamaIndex 등)",
      "reason": "선택 이유"
    }},
    "infrastructure": {{
      "hosting": "배포 환경",
      "estimated_cost_monthly": "인프라 월 비용"
    }}
  }},
  "ux_design": {{
    "pattern": "UX 패턴명",
    "placement": "챗봇 배치 위치 및 트리거 방식",
    "conversation_flow": [
      "단계1: 사용자 진입 시 동작",
      "단계2: 질문 입력 방식",
      "단계3: 답변 표시 방식",
      "단계4: 후속 액션 (구매, 추가 질문 등)"
    ],
    "key_features": ["기능1", "기능2"],
    "benchmark_reference": "참고한 경쟁사 UX와 차별점"
  }},
  "data_pipeline": {{
    "ingestion": "데이터 수집/인덱싱 방법",
    "chunking_strategy": "청킹 전략",
    "embedding_model": "임베딩 모델",
    "update_frequency": "업데이트 주기",
    "data_sources": ["소스1", "소스2"]
  }},
  "cost_simulation": {{
    "assumptions": {{
      "monthly_queries": "월 예상 쿼리 수",
      "avg_tokens_per_query": "쿼리당 평균 토큰",
      "cache_hit_rate": "캐시 히트율"
    }},
    "monthly_breakdown": [
      {{"item": "LLM API", "cost": "비용", "note": "비고"}},
      {{"item": "Vector DB", "cost": "비용", "note": "비고"}},
      {{"item": "인프라", "cost": "비용", "note": "비고"}}
    ],
    "total_monthly": "총 월 비용",
    "breakeven": "BEP 조건 (CVR 개선 X%면 비용 회수)"
  }},
  "implementation_roadmap": [
    {{
      "week": "1-2주차",
      "tasks": ["작업1", "작업2"],
      "deliverable": "산출물",
      "team": "필요 인력"
    }}
  ],
  "risks_and_mitigations": [
    {{
      "risk": "기술 리스크",
      "impact": "high|medium|low",
      "mitigation": "대응 방안",
      "fallback": "대안"
    }}
  ]
}}
```"""

REVISION_PROMPT = """이전 가설이 스트레스 테스트에서 다음 피드백을 받았습니다:

## 피드백
{feedback}

## 이전 가설
{previous_hypothesis}

## Qoo10 프로필
{profile}

피드백을 반영하여 가설을 수정하세요. HYPOTHESIS_PROMPT와 동일한 JSON 형식으로 응답하세요."""

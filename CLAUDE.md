# Qoo10 사업기획 에이전트

## 프로젝트 개요
Qoo10 Japan CTO가 신규 서비스/기능을 기획할 때, 데이터 기반의 경영진 설득용 기획서를 자동 생성하는 AI 에이전트.

**핵심 프레임워크**: SCQA (Situation → Complication → Question → Answer) + McKinsey 피라미드 원칙

**작동 방식 (Mode A — Claude Code 기반)**:
1. **Python** — 데이터 자동 수집 (Exa, YouTube, X, Playwright)
2. **Claude Code** — LLM 역할 (가설 수립, 평가, 합성 등 프롬프트에 JSON 응답)
3. **결과** — 6단계 JSON 산출물 (hypothesis → implementation_spec)

## 6단계 파이프라인

```
STEP 1: Hypothesis    → hypothesis.json     (SCQA 가설 수립)
STEP 2: Evidence      → evidence.json       (자동 데이터 수집 — 5개 채널 병렬)
STEP 3: Context       → context.json        (Qoo10 내부 역량/전략 적합성)
STEP 4: Stress Test   → stress_test.json    (CEO/CFO/COO 경영진 시뮬레이션)
STEP 5: Synthesis     → planning_brief.json (McKinsey 스타일 기획 브리프)
STEP 6: Benchmark     → implementation_spec.json (경쟁사 벤치마크 + 구현 사양서)
```

**Confidence Loop**: stress_test의 confidence에 따라
- ≥ 0.7 → pass (synthesis로)
- 0.4~0.7 → revise (hypothesis 수정 후 재시작)
- < 0.4 → stop (중단)

## 실행 방법

```bash
# 전체 파이프라인 시작
python3 src/planning/runner.py "기획 주제" --full-pipeline

# 단계별 실행
python3 src/planning/runner.py "토픽" --step evidence
python3 src/planning/runner.py "토픽" --step context
python3 src/planning/runner.py "토픽" --step stress_test
python3 src/planning/runner.py "토픽" --step check          # pass/revise/stop 판정
python3 src/planning/runner.py "토픽" --step synthesis
python3 src/planning/runner.py "토픽" --step benchmark      # 벤치마크 + 구현 사양서
python3 src/planning/runner.py "토픽" --step implementation  # 구현 사양서만
```

## 데이터 수집 채널

| 채널 | 수집기 | 소스 | Tier |
|------|--------|------|------|
| 경쟁사 정보 | `competitor_scanner.py` | Exa deep search | T1~T3 |
| 시장 데이터 | `market_data.py` | Exa (Statista, 야노경제연구소, METI 등) 3-전략 병렬 | T1~T3 |
| YouTube | `youtube_analyzer.py` | yt-dlp + youtube-transcript-api v1.2+ | T2 |
| X(Twitter) | `x_scanner.py` | Exa (x.com, twitter.com) | T3 |
| 스크린샷 | `visual_capture.py` | Playwright 경쟁사 UX 캡처 | Visual |
| 벤치마크 | `benchmark_collector.py` + `tech_researcher.py` | Exa (구현 사례, 기술 스택) | T3 |

## Tier 분류 (데이터 신뢰도)

| Tier | 소스 유형 | 신뢰도 |
|------|----------|--------|
| T1 | 공식 IR, 정부 통계, 연간보고서 | 95% |
| T2 | YouTube 자막, 인터뷰 | 80% |
| T3 | 뉴스, 기사, 소셜미디어 | 65% |
| T4 | AI 추정 (수집 실패 시 폴백) | 40% |

## 디렉토리 구조

```
├── src/planning/
│   ├── runner.py          # ★ 파이프라인 실행기 (CLI + 프롬프트 출력)
│   ├── prompts.py         # 6단계 프롬프트 템플릿
│   ├── schemas.py         # Pydantic 데이터 모델
│   ├── config.py          # 경쟁사 프레임워크, Tier, 임계값
│   ├── state.py           # LangGraph 상태 정의
│   ├── graph.py           # LangGraph 오케스트레이터 (Mode B용)
│   ├── cli.py             # CLI 엔트리포인트 (Mode B용)
│   ├── collectors/        # ★ 자동 데이터 수집기 (6개)
│   │   ├── competitor_scanner.py
│   │   ├── market_data.py
│   │   ├── youtube_analyzer.py
│   │   ├── x_scanner.py
│   │   ├── visual_capture.py
│   │   ├── benchmark_collector.py
│   │   └── tech_researcher.py
│   └── agents/            # LLM 에이전트 (Mode B — API 키 필요)
├── data/
│   └── qoo10_context.yaml # Qoo10 내부 프로필 (gitignored)
├── output/planning/       # 파이프라인 산출물 (gitignored)
└── tests/planning/
```

## 핵심 파일 설명

### runner.py (★ 메인 실행기)
- `run_full_pipeline()` — STEP 1 hypothesis 프롬프트 출력
- `run_evidence_step()` — STEP 2 자동 수집 + STEP 3 프롬프트 출력
- `run_stress_test_prompt()` — STEP 4 프롬프트 출력
- `check_and_revise()` — pass/revise/stop 분기
- `run_synthesis_prompt()` — STEP 5 프롬프트 출력
- `run_benchmark_step()` — STEP 6a 벤치마크 수집 + 6b 구현 사양서 프롬프트

### prompts.py (프롬프트 템플릿)
- `HYPOTHESIS_PROMPT` — SCQA 가설 수립 (JSON 스키마)
- `CONTEXT_PROMPT` — Qoo10 내부 역량 평가
- `STRESS_TEST_PROMPT` — CEO/CFO/COO 시뮬레이션
- `SYNTHESIS_PROMPT` — McKinsey 피라미드 기획 브리프
- `IMPLEMENTATION_SPEC_PROMPT` — 아키텍처, 기술 스택, 비용, 로드맵
- `REVISION_PROMPT` — 가설 수정

### schemas.py (데이터 모델)
- `Hypothesis`, `SCQA` — 가설 구조
- `EvidenceItem`, `EvidenceMatrix`, `VisualEvidence` — 근거 데이터
- `ContextResult` — 내부 역량 평가
- `StressTestVerdict`, `ExecutiveQuestion` — 경영진 검증
- `PlanningBrief` — 최종 기획 브리프

### config.py (설정)
- `COMPETITOR_FRAMEWORK` — 경쟁사 분석 프레임워크 (일본 고정: Rakuten, Amazon Japan)
- `SOURCE_TIERS` — 데이터 신뢰도 Tier
- `TIMEOUTS` — 수집기 타임아웃 (60초/개, 전체 300초)
- `CONFIDENCE_THRESHOLDS` — pass 0.7, revise 0.4

## 환경 변수

```bash
export EXA_API_KEY=your-exa-api-key     # 필수: Exa 검색 API
# export ANTHROPIC_API_KEY=...           # Mode B (API 자동화) 시 필요
```

## 필수 규칙

1. **모든 프롬프트 응답은 JSON** — 프롬프트에 명시된 JSON 스키마 엄수
2. **evidence_needed는 영어** — Exa 검색에 사용되므로 반드시 영문 키워드
3. **Tier 정확히 분류** — T1(공식), T2(YouTube), T3(뉴스/소셜), T4(AI추정)
4. **confidence 기반 판정** — stress_test 결과에 따라 pass/revise/stop 준수
5. **output/planning/에 저장** — 각 단계별 JSON 파일명 고정

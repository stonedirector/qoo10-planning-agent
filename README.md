# Qoo10 사업기획 에이전트

Qoo10 Japan의 신규 서비스/기능 기획을 자동화하는 AI 에이전트.
SCQA 가설 수립 → 데이터 수집 → 내부역량 평가 → 경영진 시뮬레이션 → 기획 브리프 → 구현 사양서까지 6단계 파이프라인.

## 파이프라인 구조

```
STEP 1: Hypothesis (SCQA 가설 수립)
    ↓
STEP 2: Evidence (자동 데이터 수집 — Exa, YouTube, X, Playwright)
    ↓
STEP 3: Context (Qoo10 내부 역량/전략 적합성 평가)
    ↓
STEP 4: Stress Test (CEO/CFO/COO 경영진 시뮬레이션)
    ↓  confidence ≥ 0.7 → pass / 0.4~0.7 → revise / < 0.4 → stop
STEP 5: Synthesis (McKinsey 스타일 기획 브리프)
    ↓
STEP 6: Benchmark & Implementation (경쟁사 벤치마크 + 구현 사양서)
```

## 작동 방식 (Mode A — Claude Code 기반)

Claude Code가 LLM 역할을 수행하고, 데이터 수집은 Python이 자동으로 처리.

```bash
# 전체 파이프라인 시작 (STEP 1 프롬프트 출력)
python3 src/planning/runner.py "AI 챗봇 PDP 리뷰 기반" --full-pipeline

# 단계별 실행
python3 src/planning/runner.py "토픽" --step evidence        # 자동 수집
python3 src/planning/runner.py "토픽" --step context         # 프롬프트 출력
python3 src/planning/runner.py "토픽" --step stress_test     # 프롬프트 출력
python3 src/planning/runner.py "토픽" --step check           # pass/revise/stop 판정
python3 src/planning/runner.py "토픽" --step synthesis       # 프롬프트 출력
python3 src/planning/runner.py "토픽" --step benchmark       # 벤치마크 수집 + 구현 사양서 프롬프트
python3 src/planning/runner.py "토픽" --step implementation  # 구현 사양서 프롬프트만
```

## 데이터 수집 채널 (6개)

| 채널 | 소스 | Tier |
|------|------|------|
| 경쟁사 정보 | Exa deep search (경쟁사 전략, 실적) | T1~T3 |
| 시장 데이터 | Exa (Statista, 야노경제연구소, METI 등) | T1~T3 |
| YouTube | yt-dlp + youtube-transcript-api | T2 |
| X(Twitter) | Exa (x.com, twitter.com) | T3 |
| 스크린샷 | Playwright (경쟁사 UX 캡처) | Visual |
| 벤치마크 | Exa (구현 사례, 기술 스택 비교) | T3 |

## 사전 준비

```bash
# 필수
pip install -r requirements.txt
export EXA_API_KEY=your-key

# YouTube 수집용
brew install yt-dlp        # 또는 pip install yt-dlp

# 스크린샷 수집용
playwright install chromium
```

## 디렉토리 구조

```
├── src/planning/
│   ├── runner.py          # 파이프라인 실행기 (CLI + 프롬프트 출력)
│   ├── prompts.py         # 6단계 프롬프트 템플릿
│   ├── schemas.py         # Pydantic 데이터 모델
│   ├── config.py          # 경쟁사 프레임워크, Tier, 임계값
│   ├── state.py           # LangGraph 상태 정의
│   ├── graph.py           # LangGraph 오케스트레이터 (Mode B)
│   ├── collectors/        # 자동 데이터 수집기
│   │   ├── competitor_scanner.py
│   │   ├── market_data.py
│   │   ├── youtube_analyzer.py
│   │   ├── x_scanner.py
│   │   ├── visual_capture.py
│   │   ├── benchmark_collector.py
│   │   └── tech_researcher.py
│   └── agents/            # LLM 에이전트 (Mode B)
├── data/
│   └── qoo10_context.yaml # Qoo10 내부 프로필 (gitignored)
├── output/planning/       # 파이프라인 산출물 (gitignored)
│   ├── hypothesis.json
│   ├── evidence.json
│   ├── context.json
│   ├── stress_test.json
│   ├── planning_brief.json
│   ├── benchmark_research.json
│   └── implementation_spec.json
└── tests/planning/        # 테스트
```

## Tier 분류

| Tier | 소스 유형 | 신뢰도 |
|------|----------|--------|
| T1 | 공식 IR, 정부 통계, 연간보고서 | 95% |
| T2 | YouTube 자막, 인터뷰 | 80% |
| T3 | 뉴스, 기사, 소셜미디어 | 65% |
| T4 | AI 추정 | 40% |

"""Service Planning 설정 — 경쟁사 프레임워크, 데이터 소스 Tier."""

COMPETITOR_FRAMEWORK = {
    "fixed_japan": ["Rakuten", "Amazon Japan"],
    "dynamic_counts": {
        "japan": 2,
        "korea": 3,
        "global": 2,
    },
    "min_total": 5,
}

SOURCE_TIERS = {
    1: {"name": "공식 IR/연간보고서", "confidence": 0.95},
    2: {"name": "YouTube 자막", "confidence": 0.80},
    3: {"name": "뉴스/기사", "confidence": 0.65},
    4: {"name": "AI 추정", "confidence": 0.40},
}

TIMEOUTS = {
    "collector": 60,
    "evidence_total": 300,
    "loop_total": 900,
}

CONFIDENCE_THRESHOLDS = {
    "pass": 0.7,
    "revise": 0.4,
}

AGENT_MODELS = {
    "hypothesis": "claude-sonnet-4-20250514",
    "evidence": "claude-haiku-4-5-20251001",
    "context": "claude-sonnet-4-20250514",
    "stress_test": "claude-sonnet-4-20250514",
    "synthesis": "claude-sonnet-4-20250514",
}

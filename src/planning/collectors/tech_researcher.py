"""기술 스택 리서치 — LLM/VectorDB/RAG 아키텍처 비교 조사."""
from __future__ import annotations
import os, asyncio
from src.planning.schemas import EvidenceItem


def _get_exa():
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        return None
    from exa_py import Exa
    return Exa(api_key=api_key)


async def _search_tech(query: str, category: str, num_results: int = 5) -> list[EvidenceItem]:
    """기술 관련 deep search."""
    exa = _get_exa()
    if not exa:
        return []
    items = []
    try:
        r = await asyncio.to_thread(
            exa.search,
            query,
            type="deep",
            num_results=num_results,
            contents={"text": {"max_characters": 3000}},
        )
        for hit in (r.results or []):
            text = (hit.text or "").strip()
            if not text:
                continue
            items.append(EvidenceItem(
                claim=f"[Tech:{category}] {text[:500]}",
                supports=True,
                confidence=0.70,
                tier=3,
                source_url=hit.url,
                source_type=f"tech_{category}",
            ))
    except Exception:
        pass
    return items


# 기술 카테고리별 검색 쿼리 정의
TECH_QUERIES = {
    "llm_comparison": [
        "LLM comparison Claude Haiku vs GPT-4o-mini vs Gemini Flash cost performance Japanese",
        "best LLM for Japanese language ecommerce chatbot 2025",
    ],
    "vector_db": [
        "vector database comparison Pinecone Qdrant pgvector Weaviate ecommerce 2025",
        "best vector database for RAG production deployment",
    ],
    "rag_architecture": [
        "RAG architecture patterns ecommerce product review chatbot",
        "advanced RAG techniques chunking retrieval reranking production",
    ],
    "cost_optimization": [
        "LLM API cost optimization caching embedding ecommerce chatbot",
        "reduce LLM inference cost production RAG system",
    ],
    "ux_pattern": [
        "ecommerce product page chatbot UI UX design pattern best practice",
        "AI shopping assistant user interface design conversion rate",
    ],
    "open_source": [
        "open source RAG framework LangChain LlamaIndex ecommerce product review",
        "open source ecommerce AI chatbot GitHub project",
    ],
}


async def collect_tech_research(topic: str, categories: list[str] | None = None) -> list[EvidenceItem]:
    """기술 스택 리서치 — 카테고리별 병렬 검색.

    Args:
        topic: 기획 주제
        categories: 조사할 카테고리 (None이면 전체)
    """
    if categories is None:
        categories = list(TECH_QUERIES.keys())

    tasks = []
    for cat in categories:
        queries = TECH_QUERIES.get(cat, [])
        for q in queries:
            tasks.append(_search_tech(q, cat, num_results=3))

    results = await asyncio.gather(*tasks)
    items = []
    seen_urls = set()
    for batch in results:
        for item in batch:
            url = item.source_url or ""
            if url not in seen_urls:
                seen_urls.add(url)
                items.append(item)

    return items

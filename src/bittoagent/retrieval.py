"""Deterministic keyword, rank-fusion, and optional reranking baselines."""

import re
from collections import Counter

from bittoagent.chunking import Chunk
from bittoagent.search import SearchResult


def terms(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def keyword_search(query: str, chunks: list[Chunk], *, limit: int = 5) -> list[SearchResult]:
    if limit <= 0:
        raise ValueError("limit must be positive")
    query_terms = set(terms(query))
    results = []
    for chunk in chunks:
        frequencies = Counter(terms(chunk.text))
        score = float(sum(frequencies[term] for term in query_terms))
        if score:
            results.append(SearchResult(chunk, score))
    return sorted(results, key=lambda result: result.score, reverse=True)[:limit]


def identity(chunk: Chunk) -> tuple:
    return (chunk.source_id, chunk.path, chunk.page, chunk.start, chunk.end)


def hybrid_search(semantic: list[SearchResult], lexical: list[SearchResult], *, limit: int = 5, rank_constant: int = 60) -> list[SearchResult]:
    """Combine rankings using reciprocal-rank fusion, not raw score mixing."""
    if limit <= 0 or rank_constant <= 0:
        raise ValueError("limit and rank_constant must be positive")
    scores: dict[tuple, float] = {}
    chunks: dict[tuple, Chunk] = {}
    for ranking in (semantic, lexical):
        seen = set()
        for rank, result in enumerate(ranking, start=1):
            key = identity(result.chunk)
            if key in seen:
                continue
            seen.add(key)
            chunks[key] = result.chunk
            scores[key] = scores.get(key, 0.0) + 1.0 / (rank_constant + rank)
    return [SearchResult(chunks[key], scores[key]) for key in sorted(scores, key=lambda item: scores[item], reverse=True)[:limit]]


def rerank_keyword_overlap(query: str, results: list[SearchResult]) -> list[SearchResult]:
    """Optional lexical overlap reranker; ties retain the original ordering."""
    query_terms = set(terms(query))
    return sorted(results, key=lambda result: len(query_terms.intersection(terms(result.chunk.text))), reverse=True)

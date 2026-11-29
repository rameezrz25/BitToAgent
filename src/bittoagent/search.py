"""Small in-memory cosine-similarity baseline for retrieval."""

import math
from dataclasses import dataclass

from bittoagent.chunking import Chunk


def cosine_similarity(left: list[float], right: list[float]) -> float:
    """Compare nonzero finite vectors of equal dimension."""
    if not left or len(left) != len(right):
        raise ValueError("vectors must be nonempty and have equal dimensions")
    try:
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in left + right):
            raise ValueError("vectors must contain finite numbers")
    except OverflowError as exc:
        raise ValueError("vectors must contain finite numbers") from exc
    left_norm, right_norm = math.hypot(*left), math.hypot(*right)
    if not left_norm or not right_norm or not math.isfinite(left_norm) or not math.isfinite(right_norm):
        raise ValueError("vectors must have finite, nonzero norms")
    return sum((a / left_norm) * (b / right_norm) for a, b in zip(left, right))


@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    score: float


class InMemoryIndex:
    """Index vectors supplied by the caller; not persistent or model-aware."""

    def __init__(self) -> None:
        self._entries: list[tuple[Chunk, list[float]]] = []
        self._dimension: int | None = None

    def add(self, chunk: Chunk, vector: list[float]) -> None:
        cosine_similarity(vector, vector)  # Reject malformed and zero vectors.
        if self._dimension is not None and len(vector) != self._dimension:
            raise ValueError("vector dimension differs from index")
        self._dimension = len(vector)
        self._entries.append((chunk, list(vector)))

    def all_chunks(self) -> list[Chunk]:
        return [chunk for chunk, _ in self._entries]

    def search(self, query: list[float], *, limit: int = 5) -> list[SearchResult]:
        if limit <= 0:
            raise ValueError("limit must be positive")
        cosine_similarity(query, query)
        if self._dimension is not None and len(query) != self._dimension:
            raise ValueError("query dimension differs from index")
        results = [SearchResult(chunk, cosine_similarity(query, vector)) for chunk, vector in self._entries]
        return sorted(results, key=lambda result: result.score, reverse=True)[:limit]

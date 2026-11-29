import math

import pytest

from bittoagent.chunking import Chunk
from bittoagent.search import InMemoryIndex, cosine_similarity


def chunk(text):
    return Chunk(text, text, text + ".md", None, 0, len(text))


def test_relevant_chunk_ranks_first():
    index = InMemoryIndex()
    index.add(chunk("memory"), [1.0, 0.0])
    index.add(chunk("UART"), [0.0, 1.0])
    results = index.search([0.1, 0.9], limit=2)
    assert [item.chunk.text for item in results] == ["UART", "memory"]
    assert results[0].score > results[1].score


def test_index_copies_vectors_and_rejects_mismatch():
    index = InMemoryIndex()
    vector = [1.0, 0.0]
    index.add(chunk("one"), vector)
    vector[0] = 0.0
    assert index.search([1.0, 0.0])[0].score == pytest.approx(1.0)
    with pytest.raises(ValueError, match="dimension"):
        index.add(chunk("two"), [1.0])
    with pytest.raises(ValueError, match="dimension"):
        index.search([1.0])


@pytest.mark.parametrize("left,right", [([], []), ([1], [1, 2]), ([0], [1]), ([math.nan], [1]), ([True], [1]), ([10**400], [1])])
def test_invalid_vectors(left, right):
    with pytest.raises(ValueError):
        cosine_similarity(left, right)


def test_empty_index_and_limit():
    index = InMemoryIndex()
    assert index.search([1.0]) == []
    with pytest.raises(ValueError, match="positive"):
        index.search([1.0], limit=0)

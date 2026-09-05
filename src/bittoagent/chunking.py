"""Deterministic character-based document chunking."""

from dataclasses import dataclass

from bittoagent.documents import Document


@dataclass(frozen=True)
class Chunk:
    text: str
    source_id: str
    path: str
    page: int | None
    start: int
    end: int
    start_line: int | None = None
    end_line: int | None = None


def chunk_document(document: Document, *, size: int = 1000, overlap: int = 100) -> list[Chunk]:
    """Split text by Unicode character offsets; preserve original metadata.

    Offsets are start-inclusive and end-exclusive within the input document.
    An empty document produces no chunks. This is not token-aware splitting.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be nonnegative and smaller than size")
    chunks: list[Chunk] = []
    start = 0
    while start < len(document.text):
        end = min(start + size, len(document.text))
        chunks.append(Chunk(document.text[start:end], document.source_id, document.path, document.page, start, end))
        if end == len(document.text):
            break
        start = end - overlap
    return chunks

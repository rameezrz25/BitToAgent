import pytest

from bittoagent.chunking import chunk_document
from bittoagent.documents import Document


def test_chunks_preserve_overlap_offsets_and_metadata():
    document = Document(text="abcdefghij", source_id="SYS-1", path="sample.pdf", page=2)
    chunks = chunk_document(document, size=4, overlap=1)
    assert [(chunk.text, chunk.start, chunk.end) for chunk in chunks] == [
        ("abcd", 0, 4), ("defg", 3, 7), ("ghij", 6, 10)
    ]
    assert all((chunk.source_id, chunk.path, chunk.page) == ("SYS-1", "sample.pdf", 2) for chunk in chunks)


def test_empty_exact_and_unicode_boundaries():
    assert chunk_document(Document("", "id", "path"), size=3, overlap=0) == []
    chunks = chunk_document(Document("éabc", "id", "path"), size=4, overlap=0)
    assert len(chunks) == 1
    assert chunks[0].text == "éabc"
    assert (chunks[0].start, chunks[0].end) == (0, 4)


@pytest.mark.parametrize("size,overlap", [(0, 0), (-1, 0), (3, -1), (3, 3), (3, 4)])
def test_invalid_chunk_configuration(size, overlap):
    with pytest.raises(ValueError):
        chunk_document(Document("text", "id", "path"), size=size, overlap=overlap)

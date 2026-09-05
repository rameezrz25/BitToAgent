import pytest
import subprocess
import sys

pytest.importorskip("chromadb")

from bittoagent.chroma_index import ChromaIndex
from bittoagent.chunking import Chunk


def test_persistent_index_reopens_and_preserves_sources(tmp_path):
    chunk = Chunk("UART RX_READY", "SYS-UART-001", "uart.md", 2, 0, 13)
    index = ChromaIndex(tmp_path, model="test-embedding")
    index.add(chunk, [1.0, 0.0])
    reopened = ChromaIndex(tmp_path, model="test-embedding")
    results = reopened.search([1.0, 0.0])
    assert len(results) == 1
    assert results[0].chunk == chunk
    assert results[0].score == pytest.approx(1.0)
    with pytest.raises(ValueError, match="model differs"):
        ChromaIndex(tmp_path, model="other-model")
    with pytest.raises(ValueError, match="dimensions"):
        index.search([1.0, 0.0, 0.0])


def test_persistence_across_processes_and_code_lines(tmp_path):
    chunk = Chunk("int ready(void) { return 1; }", "CODE", "driver.c", None, 0, 29, 4, 4)
    index = ChromaIndex(tmp_path, model="test-embedding")
    index.add(chunk, [1.0, 0.0])
    script = 'from bittoagent.chroma_index import ChromaIndex; import sys; r=ChromaIndex(sys.argv[1], model="test-embedding").search([1.0,0.0])[0]; print(r.chunk.source_id, r.chunk.start_line, r.chunk.end_line)'
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "CODE 4 4"


def test_batch_limit_is_checked_before_index_write(tmp_path, monkeypatch):
    index = ChromaIndex(tmp_path, model="test-embedding")
    monkeypatch.setattr(index._client, "get_max_batch_size", lambda: 1)
    chunks = [Chunk("one", "one", "one.md", None, 0, 3), Chunk("two", "two", "two.md", None, 0, 3)]
    with pytest.raises(ValueError, match="batch limit"):
        index.add_many(chunks, [[1.0, 0.0], [0.0, 1.0]])
    assert index.all_chunks() == []

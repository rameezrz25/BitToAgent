import pytest

pytest.importorskip("langchain_core")

from bittoagent.chunking import Chunk
from bittoagent.langchain_rag import LangChainRAG
from bittoagent.model import FakeModel
from bittoagent.rag import RAGService
from bittoagent.search import InMemoryIndex


class FakeEmbedder:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def test_langchain_reuses_retrieval_and_source_metadata():
    index = InMemoryIndex()
    chunk = Chunk("RX_READY is set", "UART", "uart.md", 2, 0, 15)
    index.add(chunk, [1.0, 0.0])
    model = FakeModel('{"answer":"Ready.","citations":[{"source_id":"UART","page":2}]}')
    service = RAGService(FakeEmbedder(), index, model)
    adapter = LangChainRAG(service)
    assert adapter.retriever.invoke("question")[0].metadata["source_id"] == service.retrieve("question")[0].chunk.source_id
    assert adapter.ask("question").citations[0].page == 2

"""Optional LangChain runnable that reuses the existing RAG contracts."""

from bittoagent.chunking import Chunk
from bittoagent.rag import RAGService
from bittoagent.search import SearchResult


class LangChainRAG:
    def __init__(self, service: RAGService):
        try:
            from langchain_core.documents import Document
            from langchain_core.runnables import RunnableLambda
        except ImportError as exc:
            raise RuntimeError('LangChain RAG requires pip install -e ".[langchain]"') from exc

        def retrieve(question: str):
            return [Document(page_content=result.chunk.text, metadata={"source_id": result.chunk.source_id, "path": result.chunk.path, "page": result.chunk.page, "start": result.chunk.start, "end": result.chunk.end, "start_line": result.chunk.start_line, "end_line": result.chunk.end_line, "score": result.score}) for result in service.retrieve(question)]

        self.retriever = RunnableLambda(retrieve)
        self.service = service

    def ask(self, question: str):
        documents = self.retriever.invoke(question)
        evidence = []
        for document in documents:
            meta = document.metadata
            chunk = Chunk(document.page_content, meta["source_id"], meta["path"], meta["page"], meta["start"], meta["end"], meta["start_line"], meta["end_line"])
            evidence.append(SearchResult(chunk, meta["score"]))
        return self.service.answer(question, evidence)

"""Optional persistent Chroma index with explicit caller-provided embeddings."""

import hashlib
import json
from pathlib import Path

from bittoagent.chunking import Chunk
from bittoagent.search import SearchResult, cosine_similarity


def chunk_id(chunk: Chunk) -> str:
    identity = json.dumps([chunk.source_id, chunk.path, chunk.page, chunk.start, chunk.end], ensure_ascii=False)
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


class ChromaIndex:
    def __init__(self, directory: str | Path, *, model: str, collection: str = "bittoagent"):
        if not model.strip():
            raise ValueError("embedding model must not be empty")
        try:
            import chromadb
            from chromadb.config import Settings
            from chromadb.errors import ChromaError
        except ImportError as exc:
            raise RuntimeError('Persistent indexing requires pip install -e ".[rag]"') from exc
        self._error = ChromaError
        try:
            self._client = chromadb.PersistentClient(path=str(directory), settings=Settings(anonymized_telemetry=False))
            self._collection = self._client.get_or_create_collection(
                name=collection, embedding_function=None,
                metadata={"hnsw:space": "cosine", "embedding_model": model},
            )
        except ChromaError as exc:
            raise ValueError("Could not open the local Chroma index.") from exc
        if (self._collection.metadata or {}).get("embedding_model") != model:
            raise ValueError("index embedding model differs from requested model")
        if (self._collection.metadata or {}).get("hnsw:space") != "cosine":
            raise ValueError("index does not use cosine similarity")

    def add(self, chunk: Chunk, vector: list[float]) -> None:
        cosine_similarity(vector, vector)
        try:
            self._collection.upsert(
                ids=[chunk_id(chunk)], embeddings=[vector], documents=[chunk.text],
                metadatas=[{"source_id": chunk.source_id, "path": chunk.path, "page": chunk.page if chunk.page is not None else -1, "start": chunk.start, "end": chunk.end, "start_line": chunk.start_line if chunk.start_line is not None else -1, "end_line": chunk.end_line if chunk.end_line is not None else -1}],
            )
        except self._error as exc:
            raise ValueError("Could not add embedding to the local index; check vector dimensions.") from exc

    def add_many(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if not chunks or len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must be nonempty and have equal counts")
        dimensions = {len(vector) for vector in vectors}
        if len(dimensions) != 1:
            raise ValueError("all embeddings must have the same dimension")
        for vector in vectors:
            cosine_similarity(vector, vector)
        ids = [chunk_id(chunk) for chunk in chunks]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate chunk identities")
        self.check_batch_size(len(chunks))
        try:
            self._collection.add(
                ids=ids, embeddings=vectors, documents=[chunk.text for chunk in chunks],
                metadatas=[{"source_id": chunk.source_id, "path": chunk.path, "page": chunk.page if chunk.page is not None else -1, "start": chunk.start, "end": chunk.end, "start_line": chunk.start_line if chunk.start_line is not None else -1, "end_line": chunk.end_line if chunk.end_line is not None else -1} for chunk in chunks],
            )
        except self._error as exc:
            raise ValueError("Could not add embeddings to the local index; check vector dimensions and duplicates.") from exc

    def check_batch_size(self, count: int) -> None:
        try:
            maximum = self._client.get_max_batch_size()
        except self._error as exc:
            raise ValueError("Could not determine the local index batch limit.") from exc
        if count > maximum:
            raise ValueError(f"Ingestion contains {count} chunks, exceeding the index batch limit of {maximum}; split the input into smaller files or batches")

    def all_chunks(self) -> list[Chunk]:
        try:
            records = self._collection.get(include=["documents", "metadatas"])
        except self._error as exc:
            raise ValueError("Could not read the local index.") from exc
        chunks = []
        for text, meta in zip(records["documents"], records["metadatas"], strict=True):
            page = None if meta["page"] == -1 else meta["page"]
            start_line = meta.get("start_line", -1)
            end_line = meta.get("end_line", -1)
            chunks.append(Chunk(text, meta["source_id"], meta["path"], page, meta["start"], meta["end"], None if start_line == -1 else start_line, None if end_line == -1 else end_line))
        return chunks

    def search(self, query: list[float], *, limit: int = 5) -> list[SearchResult]:
        if limit <= 0:
            raise ValueError("limit must be positive")
        cosine_similarity(query, query)
        try:
            count = self._collection.count()
            if count == 0:
                return []
            response = self._collection.query(query_embeddings=[query], n_results=min(limit, count), include=["documents", "metadatas", "distances"])
        except self._error as exc:
            raise ValueError("Could not search the local index; check query vector dimensions.") from exc
        results = []
        for text, meta, distance in zip(response["documents"][0], response["metadatas"][0], response["distances"][0], strict=True):
            page = None if meta["page"] == -1 else meta["page"]
            start_line = meta.get("start_line", -1)
            end_line = meta.get("end_line", -1)
            chunk = Chunk(text, meta["source_id"], meta["path"], page, meta["start"], meta["end"], None if start_line == -1 else start_line, None if end_line == -1 else end_line)
            results.append(SearchResult(chunk, 1.0 - distance))
        return results

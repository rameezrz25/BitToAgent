"""Explicit local document ingestion and evidence-grounded question answering."""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from bittoagent.chroma_index import ChromaIndex
from bittoagent.chunking import chunk_document
from bittoagent.code_loader import load_c_functions
from bittoagent.documents import load_pdf, load_text
from bittoagent.embeddings import OllamaEmbeddings
from bittoagent.errors import ModelError
from bittoagent.langchain_rag import LangChainRAG
from bittoagent.ollama import OllamaClient
from bittoagent.rag import ModelAnswer, RAGService


def register_rag_parsers(subparsers) -> None:
    ingest = subparsers.add_parser("ingest", help="Index local PDF, text, Markdown or C files")
    ingest.add_argument("paths", nargs="+", help="One or more local files")
    ingest.add_argument("--source-id", help="Stable source ID (only for one file)")
    ingest.add_argument("--index", required=True, help="Local persistent index directory")
    ingest.add_argument("--embedding-model", required=True, help="Installed Ollama embedding model")
    ingest.add_argument("--endpoint", default="http://127.0.0.1:11434", help="Ollama server URL")
    ingest.add_argument("--chunk-size", type=int, default=1000)
    ingest.add_argument("--overlap", type=int, default=100)
    ingest.add_argument("--timeout", type=float, default=60.0)
    ingest.add_argument("--ocr", action="store_true", help="Run optional OCR on pages without embedded text")
    ingest.add_argument("--ocr-all", action="store_true", help="Run optional OCR on every PDF page, including mixed-content pages")
    ingest.add_argument("--pdf-password-env", help="Environment variable containing the PDF password")

    ask = subparsers.add_parser("ask", help="Ask a question about indexed local documents")
    ask.add_argument("question", help="Question to answer using indexed evidence")
    ask.add_argument("--index", required=True, help="Local persistent index directory")
    ask.add_argument("--embedding-model", required=True, help="Same Ollama embedding model used for indexing")
    ask.add_argument("--model", default="llama3.2:latest", help="Ollama chat model")
    ask.add_argument("--endpoint", default="http://127.0.0.1:11434", help="Ollama server URL")
    ask.add_argument("--retrieval", choices=("semantic", "keyword", "hybrid"), default="semantic")
    ask.add_argument("--rerank", action="store_true", help="Apply the optional lexical overlap reranker")
    ask.add_argument("--langchain", action="store_true", help="Use the optional LangChain RAG adapter")
    ask.add_argument("--limit", type=int, default=5)
    ask.add_argument("--timeout", type=float, default=60.0)


def automatic_source_id(path: Path) -> str:
    name = re.sub(r"[^A-Za-z0-9_.-]+", "-", path.name).strip("-.") or "document"
    digest = hashlib.sha256(str(path.resolve()).encode("utf-8")).hexdigest()[:12]
    return f"{name}-{digest}"


def ingest(args) -> int:
    if args.source_id and len(args.paths) != 1:
        raise ValueError("--source-id can be used only with one input file")
    if args.source_id is not None and not args.source_id.strip():
        raise ValueError("--source-id must not be empty")
    password = None
    if args.pdf_password_env:
        password = os.environ.get(args.pdf_password_env)
        if not password:
            raise ValueError("PDF password environment variable is missing or empty")
    if args.chunk_size <= 0 or args.overlap < 0 or args.overlap >= args.chunk_size:
        raise ValueError("chunk size must be positive and overlap must be smaller than chunk size")
    index = ChromaIndex(args.index, model=args.embedding_model)
    existing_ids = {chunk.source_id for chunk in index.all_chunks()}
    chunks = []
    source_ids: set[str] = set()
    for name in args.paths:
        path = Path(name).expanduser().resolve(strict=True)
        source_id = args.source_id or automatic_source_id(path)
        if source_id in existing_ids or source_id in source_ids:
            raise ValueError(f"source ID already exists in this index: {source_id}; use a new index or a different ID")
        source_ids.add(source_id)
        if path.suffix.lower() == ".c":
            file_chunks = load_c_functions(path, source_id=source_id)
        elif path.suffix.lower() == ".pdf":
            pages = load_pdf(path, source_id=source_id, password=password, ocr=args.ocr, ocr_all=args.ocr_all)
            empty_pages = [page.page for page in pages if not page.text.strip()]
            if empty_pages:
                hint = "check image quality and OCR language" if args.ocr or args.ocr_all else "try --ocr for scanned pages"
                print(f"Warning: {path.name} pages {', '.join(map(str, empty_pages))} have no extractable text; {hint}.", file=sys.stderr)
            file_chunks = [chunk for page in pages for chunk in chunk_document(page, size=args.chunk_size, overlap=args.overlap) if chunk.text.strip()]
        else:
            document = load_text(path, source_id=source_id)
            file_chunks = [chunk for chunk in chunk_document(document, size=args.chunk_size, overlap=args.overlap) if chunk.text.strip()]
        if not file_chunks:
            if path.suffix.lower() == ".pdf" and not (args.ocr or args.ocr_all):
                raise ValueError(f"No extractable text in {path.name}; try --ocr for scanned PDFs")
            raise ValueError(f"No extractable text or functions in {path.name}")
        chunks.extend(file_chunks)
    index.check_batch_size(len(chunks))
    embedder = OllamaEmbeddings(args.embedding_model, args.endpoint, args.timeout)
    vectors = []
    for offset in range(0, len(chunks), 32):
        vectors.extend(embedder.embed([chunk.text for chunk in chunks[offset:offset + 32]]))
    index.add_many(chunks, vectors)
    print(f"Indexed {len(chunks)} chunks from {len(source_ids)} file(s). Source IDs: {', '.join(sorted(source_ids))}")
    return 0


def ask(args) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be positive")
    index = ChromaIndex(args.index, model=args.embedding_model)
    service = RAGService(OllamaEmbeddings(args.embedding_model, args.endpoint, args.timeout), index, OllamaClient(args.endpoint, args.model, args.timeout, json_mode=ModelAnswer.model_json_schema()), limit=args.limit, mode=args.retrieval, rerank=args.rerank)
    response = LangChainRAG(service).ask(args.question) if args.langchain else service.ask(args.question)
    print(json.dumps(response.model_dump(), ensure_ascii=False, indent=2))
    return 0


def run(args) -> int:
    try:
        return ingest(args) if args.command == "ingest" else ask(args)
    except (ValueError, ModelError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

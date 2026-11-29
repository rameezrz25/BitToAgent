"""Small local text-document loader for the RAG learning example."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Document:
    """Text and source metadata preserved for downstream retrieval."""

    text: str
    source_id: str
    path: str
    page: int | None = None


def load_text(path: str | Path, *, source_id: str) -> Document:
    """Read one UTF-8 Markdown or text file and attach its supplied source ID.

    The caller chooses the file and is responsible for access policy. This
    loader does not scan directories, sandbox paths, or parse a manifest.
    """
    file_path = Path(path)
    if not source_id.strip():
        raise ValueError("source_id must not be empty")
    if file_path.suffix.lower() not in {".md", ".txt"}:
        raise ValueError("expected a Markdown or text file")
    return Document(text=file_path.read_text(encoding="utf-8"), source_id=source_id, path=str(file_path))


def load_pdf(path: str | Path, *, source_id: str) -> list[Document]:
    """Extract one document per PDF page, using one-based page numbers.

    PDF support is optional and handles embedded text, not OCR. The caller is
    responsible for access policy and selecting trusted files.
    """
    file_path = Path(path)
    if not source_id.strip():
        raise ValueError("source_id must not be empty")
    if file_path.suffix.lower() != ".pdf":
        raise ValueError("expected a PDF file")
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError('PDF support requires installation with pip install -e ".[pdf]"') from exc
    reader = PdfReader(file_path)
    return [Document(text=page.extract_text() or "", source_id=source_id, path=str(file_path), page=index)
            for index, page in enumerate(reader.pages, start=1)]

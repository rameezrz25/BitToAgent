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


def load_pdf(path: str | Path, *, source_id: str, password: str | None = None, ocr: bool = False, ocr_all: bool = False) -> list[Document]:
    """Extract one document per PDF page, using one-based page numbers.

    OCR is optional and normally used for pages without embedded text. With
    ocr_all, extracted OCR text is appended to embedded text. The caller is
    responsible for access policy and selecting trusted files.
    """
    file_path = Path(path)
    if not source_id.strip():
        raise ValueError("source_id must not be empty")
    if file_path.suffix.lower() != ".pdf":
        raise ValueError("expected a PDF file")
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError, FileNotDecryptedError
    except ImportError as exc:
        raise RuntimeError('PDF support requires installation with pip install -e ".[pdf]"') from exc
    try:
        reader = PdfReader(file_path)
        if reader.is_encrypted and not reader.decrypt(password or ""):
            raise ValueError("PDF is password-protected or the supplied password is incorrect")
        pages = [Document(text=page.extract_text() or "", source_id=source_id, path=str(file_path), page=index)
                 for index, page in enumerate(reader.pages, start=1)]
        selected = [page.page for page in pages if ocr_all or not page.text.strip()]
        if (ocr or ocr_all) and selected:
            from bittoagent.ocr import ocr_pdf_pages
            scanned = ocr_pdf_pages(file_path, selected, password=password)
            pages = [Document(text="\n".join(part for part in (page.text, scanned.get(page.page, "")) if part.strip()), source_id=page.source_id, path=page.path, page=page.page) for page in pages]
        return pages
    except (PdfReadError, FileNotDecryptedError) as exc:
        raise ValueError("PDF is malformed or cannot be decrypted") from exc

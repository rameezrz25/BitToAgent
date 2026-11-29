"""Create a synthetic text PDF at test time; no binary fixture is committed."""

import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from bittoagent.documents import load_pdf


def test_pdf_page_numbers_and_source_metadata(tmp_path):
    path = tmp_path / "synthetic.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawString(72, 720, "Page one: synthetic memory example")
    pdf.showPage()
    pdf.drawString(72, 720, "Page two: synthetic UART example")
    pdf.save()

    pages = load_pdf(path, source_id="SYS-PDF-001")
    assert len(pages) == 2
    assert [page.page for page in pages] == [1, 2]
    assert all(page.source_id == "SYS-PDF-001" and page.path == str(path) for page in pages)
    assert "memory example" in pages[0].text
    assert "UART example" in pages[1].text


def test_pdf_loader_rejects_bad_input(tmp_path):
    with pytest.raises(ValueError, match="source_id"):
        load_pdf(tmp_path / "example.pdf", source_id=" ")
    with pytest.raises(ValueError, match="PDF"):
        load_pdf(tmp_path / "example.txt", source_id="id")
    with pytest.raises(FileNotFoundError):
        load_pdf(tmp_path / "missing.pdf", source_id="id")
    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"not a pdf")
    with pytest.raises(ValueError, match="malformed"):
        load_pdf(corrupt, source_id="id")


def test_password_protected_pdf(tmp_path):
    original = tmp_path / "original.pdf"
    pdf = canvas.Canvas(str(original))
    pdf.drawString(72, 720, "Private synthetic fixture")
    pdf.save()
    protected = tmp_path / "protected.pdf"
    writer = PdfWriter()
    writer.append(PdfReader(original))
    writer.encrypt("test-password", algorithm="AES-256")
    with protected.open("wb") as stream:
        writer.write(stream)
    with pytest.raises(ValueError, match="password"):
        load_pdf(protected, source_id="id")
    assert "Private synthetic fixture" in load_pdf(protected, source_id="id", password="test-password")[0].text


def test_ocr_all_includes_mixed_page_content(tmp_path, monkeypatch):
    path = tmp_path / "mixed.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawString(72, 720, "Embedded text")
    pdf.save()
    monkeypatch.setattr("bittoagent.ocr.ocr_pdf_pages", lambda path, pages, password=None: {1: "Text from image"})
    page = load_pdf(path, source_id="id", ocr_all=True)[0]
    assert "Embedded text" in page.text
    assert "Text from image" in page.text

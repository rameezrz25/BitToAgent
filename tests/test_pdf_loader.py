"""Create a synthetic text PDF at test time; no binary fixture is committed."""

import pytest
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

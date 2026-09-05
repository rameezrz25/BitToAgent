import io
from pathlib import Path

import pytest

pytest.importorskip("rapidocr")
pytest.importorskip("pypdfium2")

import reportlab
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from bittoagent.documents import load_pdf


def test_scanned_pdf_ocr_keeps_page_metadata(tmp_path):
    font_path = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
    image = Image.new("RGB", (1400, 300), "white")
    ImageDraw.Draw(image).text((80, 80), "DEVICE READY 123", fill="black", font=ImageFont.truetype(str(font_path), 85))
    image_bytes = io.BytesIO()
    image.save(image_bytes, format="PNG")
    image_bytes.seek(0)
    path = tmp_path / "scan.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawImage(ImageReader(image_bytes), 72, 450, width=468, height=100)
    pdf.save()
    assert not load_pdf(path, source_id="SCAN")[0].text.strip()
    pages = load_pdf(path, source_id="SCAN", ocr=True)
    assert pages[0].page == 1
    assert "READY" in pages[0].text.upper()

    protected = tmp_path / "protected-scan.pdf"
    writer = PdfWriter()
    writer.append(PdfReader(path))
    writer.encrypt("synthetic-password", algorithm="AES-256")
    with protected.open("wb") as stream:
        writer.write(stream)
    protected_pages = load_pdf(protected, source_id="SCAN", password="synthetic-password", ocr=True)
    assert "READY" in protected_pages[0].text.upper()

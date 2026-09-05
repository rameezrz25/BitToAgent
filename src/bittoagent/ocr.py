"""Optional local OCR for image-only PDF pages."""

from pathlib import Path


def ocr_pdf_pages(path: str | Path, pages: list[int], *, password: str | None = None) -> dict[int, str]:
    try:
        import numpy as np
        import pypdfium2
        from rapidocr import RapidOCR
    except ImportError as exc:
        raise RuntimeError('Scanned PDF OCR requires pip install -e ".[ocr]"') from exc
    try:
        engine = RapidOCR()
        document = pypdfium2.PdfDocument(str(path), password=password)
        try:
            texts = {}
            for number in pages:
                page = document[number - 1]
                try:
                    bitmap = page.render(scale=2.5)
                    try:
                        image = np.asarray(bitmap.to_pil().convert("RGB"))
                        result = engine(image)
                        texts[number] = "\n".join(() if result.txts is None else result.txts)
                    finally:
                        bitmap.close()
                finally:
                    page.close()
            return texts
        finally:
            document.close()
    except Exception as exc:
        raise RuntimeError("Local PDF OCR failed; check the OCR installation, PDF and password.") from exc

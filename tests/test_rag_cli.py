import json
import sys

import pytest

pytest.importorskip("chromadb")

from bittoagent.cli import main
from bittoagent.documents import Document
from bittoagent.embeddings import OllamaEmbeddings
from bittoagent.ollama import OllamaClient
from reportlab.pdfgen import canvas
from pypdf import PdfReader, PdfWriter


def test_ingest_and_ask_arbitrary_text_file(tmp_path, monkeypatch, capsys):
    source = tmp_path / "my_notes.txt"
    source.write_text("Synthetic RX_READY means data is available.", encoding="utf-8")
    index = tmp_path / "index"
    monkeypatch.setattr(OllamaEmbeddings, "embed", lambda self, texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ingest", str(source), "--source-id", "MY-NOTES", "--index", str(index), "--embedding-model", "fake", "--chunk-size", "100", "--overlap", "0"])
    assert main() == 0
    assert "MY-NOTES" in capsys.readouterr().out

    def answer(self, messages):
        assert self.json_mode["title"] == "ModelAnswer"
        payload = json.loads(messages[1]["content"])
        assert payload["evidence"][0]["source_id"] == "MY-NOTES"
        return '{"answer":"Data is available.","citations":[{"source_id":"MY-NOTES","page":null}]}'

    monkeypatch.setattr(OllamaClient, "chat", answer)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ask", "What does RX_READY mean?", "--index", str(index), "--embedding-model", "fake"])
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["citations"][0]["source_id"] == "MY-NOTES"

    monkeypatch.setattr(sys, "argv", ["bittoagent", "ingest", str(source), "--source-id", "MY-NOTES", "--index", str(index), "--embedding-model", "fake"])
    assert main() == 1
    assert "already exists" in capsys.readouterr().err


def test_scanned_pdf_has_actionable_error(tmp_path, monkeypatch, capsys):
    source = tmp_path / "scanned.pdf"
    source.touch()
    monkeypatch.setattr("bittoagent.rag_cli.load_pdf", lambda path, source_id, **kwargs: [Document("", source_id, str(path), 1)])
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ingest", str(source), "--index", str(tmp_path / "index"), "--embedding-model", "fake"])
    assert main() == 1
    assert "--ocr" in capsys.readouterr().err


def test_arbitrary_pdf_citations_preserve_page(tmp_path, monkeypatch, capsys):
    source = tmp_path / "user supplied manual.pdf"
    pdf = canvas.Canvas(str(source))
    pdf.drawString(72, 720, "Page one: introduction")
    pdf.showPage()
    pdf.drawString(72, 720, "Page two: unique diagnostic detail")
    pdf.save()
    index = tmp_path / "index"

    def fake_embed(self, texts):
        return [[0.0, 1.0] if "diagnostic" in text else [1.0, 0.0] for text in texts]

    monkeypatch.setattr(OllamaEmbeddings, "embed", fake_embed)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ingest", str(source), "--source-id", "MANUAL", "--index", str(index), "--embedding-model", "fake"])
    assert main() == 0
    capsys.readouterr()

    def answer(self, messages):
        evidence = json.loads(messages[1]["content"])["evidence"]
        assert evidence[0]["page"] == 2
        return '{"answer":"The diagnostic detail.","citations":[{"source_id":"MANUAL","page":2}]}'

    monkeypatch.setattr(OllamaClient, "chat", answer)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ask", "diagnostic", "--index", str(index), "--embedding-model", "fake"])
    assert main() == 0
    citation = json.loads(capsys.readouterr().out)["citations"][0]
    assert citation["page"] == 2
    assert citation["path"] == str(source)


def test_password_comes_from_environment_not_cli(tmp_path, monkeypatch, capsys):
    plain = tmp_path / "plain.pdf"
    pdf = canvas.Canvas(str(plain))
    pdf.drawString(72, 720, "Synthetic protected content")
    pdf.save()
    protected = tmp_path / "protected.pdf"
    writer = PdfWriter()
    writer.append(PdfReader(plain))
    writer.encrypt("synthetic-password", algorithm="AES-256")
    with protected.open("wb") as stream:
        writer.write(stream)
    monkeypatch.setattr(OllamaEmbeddings, "embed", lambda self, texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setenv("PDF_TEST_PASSWORD", "synthetic-password")
    monkeypatch.setattr(sys, "argv", ["bittoagent", "ingest", str(protected), "--index", str(tmp_path / "index"), "--embedding-model", "fake", "--pdf-password-env", "PDF_TEST_PASSWORD"])
    assert main() == 0
    captured = capsys.readouterr()
    assert "synthetic-password" not in captured.out + captured.err

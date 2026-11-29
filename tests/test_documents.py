import pytest

from bittoagent.documents import load_text


@pytest.mark.parametrize("extension", [".md", ".txt"])
def test_load_text_preserves_content_and_metadata(tmp_path, extension):
    file_path = tmp_path / ("example" + extension)
    file_path.write_text("Synthetic UART: RX_READY.\n", encoding="utf-8")
    document = load_text(file_path, source_id="SYS-EXAMPLE-001")
    assert document.text == "Synthetic UART: RX_READY.\n"
    assert document.source_id == "SYS-EXAMPLE-001"
    assert document.path == str(file_path)


def test_load_text_rejects_missing_id_and_unsupported_type(tmp_path):
    with pytest.raises(ValueError, match="source_id"):
        load_text(tmp_path / "example.md", source_id=" ")
    with pytest.raises(ValueError, match="Markdown or text"):
        load_text(tmp_path / "example.pdf", source_id="example")


def test_load_text_reports_missing_or_invalid_utf8(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_text(tmp_path / "missing.txt", source_id="missing")
    file_path = tmp_path / "invalid.txt"
    file_path.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        load_text(file_path, source_id="invalid")

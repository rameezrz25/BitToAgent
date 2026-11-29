import pytest

pytest.importorskip("tree_sitter")
pytest.importorskip("tree_sitter_c")

from bittoagent.code_loader import load_c_functions
from bittoagent.retrieval import keyword_search


def test_c_functions_have_path_and_lines_and_are_searchable(tmp_path):
    path = tmp_path / "driver.c"
    path.write_text('/* synthetic */\nint uart_ready(void) {\n  return 1;\n}\n\nint other(void) { return 0; }\n', encoding="utf-8")
    chunks = load_c_functions(path, source_id="CODE-1")
    assert len(chunks) == 2
    assert chunks[0].path == str(path)
    assert (chunks[0].start_line, chunks[0].end_line) == (2, 4)
    assert keyword_search("uart_ready", chunks)[0].chunk == chunks[0]


def test_c_parse_error_is_reported(tmp_path):
    path = tmp_path / "broken.c"
    path.write_text("int broken( {", encoding="utf-8")
    with pytest.raises(ValueError, match="syntax errors"):
        load_c_functions(path, source_id="broken")

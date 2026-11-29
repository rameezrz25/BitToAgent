"""Extract C function definitions using Tree-sitter, without executing code."""

from pathlib import Path

from bittoagent.chunking import Chunk


def load_c_functions(path: str | Path, *, source_id: str) -> list[Chunk]:
    file_path = Path(path)
    if not source_id.strip():
        raise ValueError("source_id must not be empty")
    if file_path.suffix.lower() != ".c":
        raise ValueError("expected a C source file")
    try:
        from tree_sitter import Language, Parser
        import tree_sitter_c
    except ImportError as exc:
        raise RuntimeError('C parsing requires pip install -e ".[code]"') from exc
    source = file_path.read_bytes()
    text = source.decode("utf-8")
    tree = Parser(Language(tree_sitter_c.language())).parse(source)
    if tree.root_node.has_error:
        raise ValueError("C file contains syntax errors or unsupported preprocessing")
    chunks = []
    for node in tree.root_node.named_children:
        if node.type != "function_definition":
            continue
        start = len(source[:node.start_byte].decode("utf-8"))
        end = len(source[:node.end_byte].decode("utf-8"))
        chunks.append(Chunk(text[start:end], source_id, str(file_path), None, start, end, node.start_point.row + 1, node.end_point.row + 1))
    return chunks

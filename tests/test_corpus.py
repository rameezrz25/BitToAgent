"""Verify the synthetic corpus without external services."""

import json
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "corpus" / "systems-debugging"


def test_corpus_manifest_and_examples_are_traceable():
    manifest = json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["license"] == "Apache-2.0"
    documents = manifest["documents"]
    ids = [document["source_id"] for document in documents]
    assert ids and len(ids) == len(set(ids))
    paths = [document["path"] for document in documents]
    assert len(paths) == len(set(paths))
    assert set(paths) == {path.name for path in CORPUS.glob("*.md")}
    for document in documents:
        path = (CORPUS / document["path"]).resolve()
        assert path.parent == CORPUS.resolve()
        text = path.read_text(encoding="utf-8")
        assert f'Source ID: {document["source_id"]}' in text
        assert document["known_fact"] in text
    assert manifest["examples"]
    for example in manifest["examples"]:
        assert example["question"].strip()
        assert example["expected_source_ids"]
        assert set(example["expected_source_ids"]).issubset(ids)

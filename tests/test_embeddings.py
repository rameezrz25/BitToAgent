import io
import json
import socket
from urllib.error import HTTPError, URLError

import pytest

from bittoagent.embeddings import OllamaEmbeddings
from bittoagent.errors import ModelError


def test_embedding_request_and_response(monkeypatch):
    def fake_open(request, timeout):
        assert request.full_url == "http://localhost:11434/api/embed"
        assert timeout == 5
        assert json.loads(request.data) == {"model": "test", "input": ["first", "second"], "truncate": False}
        return io.BytesIO(b'{"embeddings":[[1,0.5],[0.2,0.3]]}')

    monkeypatch.setattr("bittoagent.embeddings.urlopen", fake_open)
    assert OllamaEmbeddings("test", "http://localhost:11434/", 5).embed(["first", "second"]) == [[1.0, 0.5], [0.2, 0.3]]


@pytest.mark.parametrize("body", [b'{}', b'{"embeddings":[]}', b'{"embeddings":[[]]}', b'{"embeddings":[[true]]}', b'{"embeddings":[[1],[1,2]]}', b'{"embeddings":[[NaN]]}', b'{"embeddings":[[' + b'9' * 400 + b']]}'])
def test_invalid_embedding_responses(monkeypatch, body):
    monkeypatch.setattr("bittoagent.embeddings.urlopen", lambda *args, **kwargs: io.BytesIO(body))
    inputs = ["one", "two"] if body == b'{"embeddings":[[1],[1,2]]}' else ["one"]
    with pytest.raises(ModelError, match="invalid embeddings"):
        OllamaEmbeddings("test").embed(inputs)


def test_timeout_and_input_validation(monkeypatch):
    def timeout(*args, **kwargs):
        raise URLError(socket.timeout())

    monkeypatch.setattr("bittoagent.embeddings.urlopen", timeout)
    with pytest.raises(ModelError, match="timed out"):
        OllamaEmbeddings("test").embed(["hello"])
    with pytest.raises(ValueError):
        OllamaEmbeddings("test").embed([" "])


def test_non_embedding_model_error_is_actionable(monkeypatch):
    def unsupported(*args, **kwargs):
        raise HTTPError("http://localhost", 501, "unsupported", {}, None)

    monkeypatch.setattr("bittoagent.embeddings.urlopen", unsupported)
    with pytest.raises(ModelError, match="choose an embedding model"):
        OllamaEmbeddings("chat-only-model").embed(["hello"])

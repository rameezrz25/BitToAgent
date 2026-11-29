import io
import json
import socket
from urllib.error import HTTPError, URLError

import pytest

from bittoagent.ollama import ModelError, OllamaClient
from bittoagent.settings import InferenceSettings


def test_chat_sends_messages_and_reads_response(monkeypatch):
    def fake_open(request, timeout):
        assert request.full_url == "http://localhost:11434/api/chat"
        assert timeout == 5
        assert json.loads(request.data) == {"model": "test", "messages": [{"role": "user", "content": "Hi"}], "stream": False}
        return io.BytesIO(b'{"message":{"content":"Hello"}}')

    monkeypatch.setattr("bittoagent.ollama.urlopen", fake_open)
    assert OllamaClient("http://localhost:11434/", "test", 5).chat([{"role": "user", "content": "Hi"}]) == "Hello"


@pytest.mark.parametrize("error, message", [
    (socket.timeout(), "timed out"),
    (URLError(socket.timeout()), "timed out"),
    (URLError("refused"), "Cannot connect"),
    (HTTPError("http://localhost", 404, "missing", {}, None), "HTTP 404"),
])
def test_request_errors(monkeypatch, error, message):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr("bittoagent.ollama.urlopen", fail)
    with pytest.raises(ModelError, match=message):
        OllamaClient().chat([])


def test_invalid_response(monkeypatch):
    monkeypatch.setattr("bittoagent.ollama.urlopen", lambda *args, **kwargs: io.BytesIO(b'{}'))
    with pytest.raises(ModelError, match="invalid response"):
        OllamaClient().chat([])


def test_stream_and_cancellation_close_response(monkeypatch):
    response = io.BytesIO(b'{"message":{"content":"Hi"},"done":false}\n{"message":{"content":"!"},"done":true}\n')

    def fake_open(request, timeout):
        body = json.loads(request.data)
        assert body["stream"] is True
        assert body["options"] == {"temperature": 0.3, "num_predict": 20}
        return response

    monkeypatch.setattr("bittoagent.ollama.urlopen", fake_open)
    client = OllamaClient(settings=InferenceSettings(0.3, 20))
    iterator = client.stream([])
    assert next(iterator) == "Hi"
    iterator.close()
    assert response.closed


def test_stream_incomplete_response(monkeypatch):
    monkeypatch.setattr("bittoagent.ollama.urlopen", lambda *args, **kwargs: io.BytesIO(b'{"message":{"content":"Hi"},"done":false}\n'))
    with pytest.raises(ModelError, match="before completion"):
        list(OllamaClient().stream([]))

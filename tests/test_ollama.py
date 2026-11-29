import io
import json
import socket
from urllib.error import HTTPError, URLError

import pytest

from bittoagent.ollama import ModelError, OllamaClient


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

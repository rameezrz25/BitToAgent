import io
import json
import socket
from urllib.error import HTTPError, URLError

import pytest

from bittoagent.errors import ModelError
from bittoagent.openai_client import OPENAI_RESPONSES_URL, OpenAIClient


def test_request_and_text_response(monkeypatch):
    def fake_open(request, timeout):
        assert request.full_url == OPENAI_RESPONSES_URL
        assert request.get_header("Authorization") == "Bearer test-key"
        assert "Authorization" not in request.headers
        assert timeout == 8
        assert json.loads(request.data) == {"model": "test-model", "input": [{"role": "user", "content": "Hi"}], "store": False}
        return io.BytesIO(b'{"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"Hello"}]}]}')

    monkeypatch.setattr("bittoagent.openai_client.urlopen", fake_open)
    assert OpenAIClient("test-key", "test-model", 8).chat([{"role": "user", "content": "Hi"}]) == "Hello"


def test_missing_key_never_calls_network(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("network must not be called")

    monkeypatch.setattr("bittoagent.openai_client.urlopen", fail)
    with pytest.raises(ModelError, match="OPENAI_API_KEY"):
        OpenAIClient("", "test").chat([])


@pytest.mark.parametrize("error, message", [
    (HTTPError(OPENAI_RESPONSES_URL, 401, "invalid", {}, None), "HTTP 401"),
    (URLError("failed"), "Cannot connect"),
    (socket.timeout(), "timed out"),
])
def test_provider_failures(monkeypatch, error, message):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr("bittoagent.openai_client.urlopen", fail)
    with pytest.raises(ModelError, match=message):
        OpenAIClient("test-key", "test").chat([])


def test_incomplete_response(monkeypatch):
    monkeypatch.setattr("bittoagent.openai_client.urlopen", lambda *args, **kwargs: io.BytesIO(b'{"status":"incomplete","output":[]}'))
    with pytest.raises(ModelError, match="incomplete"):
        OpenAIClient("test-key", "test").chat([])

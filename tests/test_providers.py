import io
import json
import socket
import sys
from urllib.error import HTTPError, URLError

import pytest

from bittoagent.cli import main
from bittoagent.errors import ModelError
from bittoagent.providers import ANTHROPIC_URL, AnthropicClient, CompatibleClient, compatible_url


def test_compatible_request(monkeypatch):
    def fake_open(request, timeout):
        assert request.full_url == "https://router.example/v1/chat/completions"
        assert request.get_header("Authorization") == "Bearer synthetic"
        assert "Authorization" not in request.headers
        assert timeout == 4
        assert json.loads(request.data) == {"model": "sample", "messages": [{"role": "user", "content": "Hi"}], "stream": False}
        return io.BytesIO(b'{"choices":[{"message":{"content":"Hello"}}]}')

    monkeypatch.setattr("bittoagent.providers.urlopen", fake_open)
    assert CompatibleClient("https://router.example/v1/", "sample", "synthetic", 4).chat([{"role": "user", "content": "Hi"}]) == "Hello"


def test_anthropic_request(monkeypatch):
    def fake_open(request, timeout):
        assert request.full_url == ANTHROPIC_URL
        assert request.get_header("Authorization") == "Bearer synthetic"
        assert request.get_header("Anthropic-version") == "2026-10-21"
        body = json.loads(request.data)
        assert body["max_tokens"] == 1024
        assert body["system"] == "rules"
        assert body["messages"] == [{"role": "user", "content": "Hi"}]
        return io.BytesIO(b'{"content":[{"type":"text","text":"Hello"}]}')

    monkeypatch.setattr("bittoagent.providers.urlopen", fake_open)
    assert AnthropicClient("sample", "synthetic").chat([{"role": "system", "content": "rules"}, {"role": "user", "content": "Hi"}]) == "Hello"


@pytest.mark.parametrize("url", ["http://remote.example/v1", "https://user:pass@example.com", "https://example.com/v1?key=secret", "file:///tmp/test", "https://example.com/#token"])
def test_reject_unsafe_endpoint(url):
    with pytest.raises(ModelError):
        compatible_url(url)


def test_local_http_allowed_and_no_key_is_explicit(monkeypatch):
    def fake_open(request, timeout):
        assert request.get_header("Authorization") is None
        return io.BytesIO(b'{"choices":[{"message":{"content":"local"}}]}')

    monkeypatch.setattr("bittoagent.providers.urlopen", fake_open)
    assert CompatibleClient("http://127.0.0.1:8000/v1", "model", "", require_key=False).chat([]) == "local"
    with pytest.raises(ModelError, match="environment variable"):
        CompatibleClient("https://example.com/v1", "model", "").chat([])


@pytest.mark.parametrize("error, message", [(HTTPError("https://example.com", 401, "bad", {}, None), "HTTP 401"), (URLError("down"), "Cannot connect"), (socket.timeout(), "timed out")])
def test_provider_errors(monkeypatch, error, message):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr("bittoagent.providers.urlopen", fail)
    with pytest.raises(ModelError, match=message):
        CompatibleClient("https://example.com/v1", "model", "synthetic").chat([])


def test_invalid_response(monkeypatch):
    monkeypatch.setattr("bittoagent.providers.urlopen", lambda *args, **kwargs: io.BytesIO(b'{"choices":[]}'))
    with pytest.raises(ModelError, match="invalid"):
        CompatibleClient("https://example.com/v1", "model", "synthetic").chat([])


def test_cli_uses_named_environment_variable(monkeypatch, capsys):
    def fake_chat(self, messages):
        assert self.api_key == "synthetic"
        assert self.model == "model"
        return "ok"

    monkeypatch.setenv("MY_PROVIDER_KEY", "synthetic")
    monkeypatch.setattr("bittoagent.providers.CompatibleClient.chat", fake_chat)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "chat", "--provider", "compatible", "--endpoint", "https://example.com/v1", "--model", "model", "--api-key-env", "MY_PROVIDER_KEY", "hello"])
    assert main() == 0
    assert capsys.readouterr().out == "ok\n"


def test_no_api_key_does_not_use_default_environment_key(monkeypatch):
    def fake_chat(self, messages):
        assert self.api_key == ""
        return "ok"

    monkeypatch.setenv("BTA_API_KEY", "synthetic")
    monkeypatch.setattr("bittoagent.providers.CompatibleClient.chat", fake_chat)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "chat", "--provider", "compatible", "--endpoint", "http://localhost:8000/v1", "--model", "model", "--no-api-key", "hello"])
    assert main() == 0

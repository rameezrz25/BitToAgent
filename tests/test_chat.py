import sys

from bittoagent.cli import MAX_TURNS, chat, main
from bittoagent.ollama import ModelError


class FakeClient:
    def __init__(self):
        self.calls = []

    def chat(self, messages):
        self.calls.append([message.copy() for message in messages])
        return "answer"


def test_one_turn(capsys):
    client = FakeClient()
    assert chat(client, "hello") == 0
    assert client.calls == [[{"role": "user", "content": "hello"}]]
    assert capsys.readouterr().out == "answer\n"


def test_system_prompt_and_estimate_are_separate(capsys):
    client = FakeClient()
    assert chat(client, "hello", system_prompt="rules", show_context_estimate=True) == 0
    assert client.calls[0] == [{"role": "system", "content": "rules"}, {"role": "user", "content": "hello"}]
    result = capsys.readouterr()
    assert result.out == "answer\n"
    assert "Estimated context tokens" in result.err


def test_interactive_history_and_quit(monkeypatch):
    answers = iter([f"question {n}" for n in range(MAX_TURNS + 2)] + ["/quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    client = FakeClient()
    assert chat(client, None) == 0
    assert client.calls[1] == [{"role": "user", "content": "question 0"}, {"role": "assistant", "content": "answer"}, {"role": "user", "content": "question 1"}]
    assert len(client.calls[-1]) == MAX_TURNS * 2 + 1
    assert client.calls[-1][0]["content"] == "question 1"


def test_unavailable_server_is_reported(capsys):
    class FailingClient:
        def chat(self, messages):
            raise ModelError("Cannot connect")

    assert chat(FailingClient(), "hello") == 1
    assert "Cannot connect" in capsys.readouterr().err


def test_interactive_eof_exits_cleanly(monkeypatch):
    def eof(_):
        raise EOFError

    monkeypatch.setattr("builtins.input", eof)
    assert chat(FakeClient(), None) == 0


def test_cli_forwards_options(monkeypatch, capsys):
    def fake_chat(self, messages):
        assert (self.endpoint, self.model, self.timeout) == ("http://localhost:1234", "test", 3.0)
        return "ok"

    monkeypatch.setattr("bittoagent.ollama.OllamaClient.chat", fake_chat)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "chat", "--endpoint", "http://localhost:1234", "--model", "test", "--timeout", "3", "hi"])
    assert main() == 0
    assert capsys.readouterr().out == "ok\n"


def test_openai_provider_uses_environment_key(monkeypatch, capsys):
    def fake_chat(self, messages):
        assert self.api_key == "test-key"
        assert self.model == "test-model"
        return "hosted answer"

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("bittoagent.openai_client.OpenAIClient.chat", fake_chat)
    monkeypatch.setattr(sys, "argv", ["bittoagent", "chat", "--provider", "openai", "--model", "test-model", "hi"])
    assert main() == 0
    assert capsys.readouterr().out == "hosted answer\n"

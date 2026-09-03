import pytest
from pydantic import BaseModel

from bittoagent.context import estimate_tokens, trim_history
from bittoagent.errors import ModelError
from bittoagent.langchain_adapter import LangChainOllamaClient
from bittoagent.model import FakeModel, ModelClient
from bittoagent.prompts import messages_for
from bittoagent.settings import InferenceSettings
from bittoagent.structured import parse_structured


def test_fake_model_contract():
    model: ModelClient = FakeModel("answer")
    messages = messages_for("question", "instructions")
    assert model.chat(messages) == "answer"
    assert model.calls == [messages]


def test_prompt_roles_are_separate():
    assert messages_for("question", "instructions") == [
        {"role": "system", "content": "instructions"},
        {"role": "user", "content": "question"},
    ]
    with pytest.raises(ValueError):
        messages_for(" ")


def test_context_budget_keeps_newest_complete_turns():
    history = [
        {"role": "user", "content": "old"},
        {"role": "assistant", "content": "old"},
        {"role": "user", "content": "new"},
        {"role": "assistant", "content": "new"},
        {"role": "user", "content": "ask"},
    ]
    assert trim_history(history, 9) == history[2:]
    assert estimate_tokens("é") == 2
    with pytest.raises(ValueError, match="exceed"):
        trim_history(history, 2)


def test_context_budget_preserves_system_and_rejects_oversize():
    messages = [{"role": "system", "content": "rules"}, {"role": "user", "content": "old"}, {"role": "assistant", "content": "old"}, {"role": "user", "content": "new"}]
    assert trim_history(messages, 8) == [messages[0], messages[-1]]
    with pytest.raises(ValueError, match="exceed"):
        trim_history(messages, 7)


def test_inference_settings_validation():
    assert InferenceSettings(0.5, 50).ollama_options() == {"temperature": 0.5, "num_predict": 50}
    for value in (-1, 3, float("nan")):
        with pytest.raises(ValueError):
            InferenceSettings(temperature=value)
    with pytest.raises(ValueError):
        InferenceSettings(max_output_tokens=0)


def test_structured_output_validation():
    class Answer(BaseModel):
        answer: str
        confidence: int

    assert parse_structured('{"answer":"ok","confidence":1}', Answer).answer == "ok"
    with pytest.raises(ModelError, match="schema"):
        parse_structured('{"answer":"ok","confidence":"not an integer"}', Answer)


def test_langchain_adapter_uses_same_chat_contract():
    class Response:
        content = "answer"

    class Backend:
        def invoke(self, messages):
            assert messages == [("user", "hello")]
            return Response()

    adapter = LangChainOllamaClient(backend=Backend())
    assert adapter.chat([{"role": "user", "content": "hello"}]) == "answer"


@pytest.mark.parametrize("backend_kind", ["fake", "langchain"])
def test_model_client_contract(backend_kind):
    class Response:
        content = "answer"

    class Backend:
        def invoke(self, messages):
            assert messages == [("system", "rules"), ("user", "hello")]
            return Response()

    client = FakeModel("answer") if backend_kind == "fake" else LangChainOllamaClient(backend=Backend())
    assert client.chat(messages_for("hello", "rules")) == "answer"

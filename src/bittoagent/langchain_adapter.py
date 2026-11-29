"""Optional LangChain Ollama adapter implementing the text-chat contract."""

from typing import Any

from bittoagent.errors import ModelError


class LangChainOllamaClient:
    def __init__(self, model: str = "llama3.2:latest", endpoint: str = "http://127.0.0.1:11434", timeout: float = 60, backend: Any = None):
        if backend is None:
            try:
                from langchain_ollama import ChatOllama
            except ImportError as exc:
                raise ModelError('Install the optional integration with pip install -e ".[langchain]".') from exc
            backend = ChatOllama(model=model, base_url=endpoint, client_kwargs={"timeout": timeout})
        self.backend = backend

    def chat(self, messages: list[dict[str, str]]) -> str:
        try:
            response = self.backend.invoke([(message["role"], message["content"]) for message in messages])
            content = response.content
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty or non-text response")
            return content
        except Exception as exc:
            raise ModelError("LangChain Ollama request failed or returned invalid text.") from exc

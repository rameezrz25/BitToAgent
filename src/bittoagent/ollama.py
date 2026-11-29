"""Minimal non-streaming Ollama chat client."""

import json
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bittoagent.errors import ModelError


class OllamaClient:
    def __init__(self, endpoint: str = "http://127.0.0.1:11434", model: str = "llama3.2:latest", timeout: float = 60.0):
        if timeout <= 0:
            raise ValueError("Timeout must be positive")
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = json.dumps({"model": self.model, "messages": messages, "stream": False}).encode("utf-8")
        request = Request(self.endpoint + "/api/chat", data=payload, headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
            content = result["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty or invalid response")
            return content
        except HTTPError as exc:
            raise ModelError(f"Ollama returned HTTP {exc.code}; check the model name and server.") from exc
        except (TimeoutError, socket.timeout) as exc:
            raise ModelError("Ollama request timed out.") from exc
        except URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise ModelError("Ollama request timed out.") from exc
            raise ModelError("Cannot connect to Ollama; check that the server is running.") from exc
        except OSError as exc:
            raise ModelError("Ollama connection failed; check that the server is running.") from exc
        except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            raise ModelError("Ollama returned an invalid response.") from exc

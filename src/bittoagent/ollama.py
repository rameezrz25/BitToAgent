"""Minimal non-streaming Ollama chat client."""

import json
import socket
from collections.abc import Iterator
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bittoagent.errors import ModelError
from bittoagent.settings import InferenceSettings


class OllamaClient:
    def __init__(self, endpoint: str = "http://127.0.0.1:11434", model: str = "llama3.2:latest", timeout: float = 60.0, settings: InferenceSettings | None = None, json_mode: bool | dict = False):
        if timeout <= 0:
            raise ValueError("Timeout must be positive")
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.settings = settings or InferenceSettings()
        self.json_mode = json_mode

    def chat(self, messages: list[dict[str, str]]) -> str:
        body = {"model": self.model, "messages": messages, "stream": False}
        if self.json_mode:
            body["format"] = self.json_mode if isinstance(self.json_mode, dict) else "json"
        if options := self.settings.ollama_options():
            body["options"] = options
        payload = json.dumps(body).encode("utf-8")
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

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """Yield response fragments; closing the iterator closes the connection."""
        body = {"model": self.model, "messages": messages, "stream": True}
        if options := self.settings.ollama_options():
            body["options"] = options
        request = Request(self.endpoint + "/api/chat", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                done = False
                for line in response:
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise ModelError("Ollama returned a streaming error.")
                    text = chunk.get("message", {}).get("content", "")
                    if not isinstance(text, str):
                        raise ValueError("Invalid stream content")
                    if text:
                        yield text
                    if chunk.get("done") is True:
                        done = True
                        break
                if not done:
                    raise ModelError("Ollama stream ended before completion.")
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
        except (ValueError, TypeError, AttributeError, UnicodeDecodeError) as exc:
            raise ModelError("Ollama returned an invalid stream.") from exc

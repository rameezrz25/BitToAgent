"""Minimal Ollama embedding adapter, independent of retrieval storage."""

import json
import math
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bittoagent.errors import ModelError


class OllamaEmbeddings:
    def __init__(self, model: str, endpoint: str = "http://127.0.0.1:11434", timeout: float = 60.0):
        if not model.strip() or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("model must be nonempty and timeout must be positive")
        self.model = model
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed nonempty text inputs, validating vector counts and dimensions."""
        if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("texts must contain nonempty strings")
        body = {"model": self.model, "input": texts, "truncate": False}
        request = Request(self.endpoint + "/api/embed", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
            vectors = result["embeddings"]
            if not isinstance(vectors, list) or len(vectors) != len(texts):
                raise ValueError("Incorrect vector count")
            dimension = None
            validated = []
            for vector in vectors:
                if not isinstance(vector, list) or not vector:
                    raise ValueError("Invalid vector")
                if dimension is None:
                    dimension = len(vector)
                if len(vector) != dimension or any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in vector):
                    raise ValueError("Invalid vector dimensions or values")
                validated.append([float(value) for value in vector])
            return validated
        except HTTPError as exc:
            if exc.code == 501:
                raise ModelError("Ollama cannot generate embeddings for this model; choose an embedding model.") from exc
            raise ModelError(f"Ollama embedding request returned HTTP {exc.code}; check the model and server.") from exc
        except (TimeoutError, socket.timeout) as exc:
            raise ModelError("Ollama embedding request timed out.") from exc
        except URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise ModelError("Ollama embedding request timed out.") from exc
            raise ModelError("Cannot connect to Ollama for embeddings.") from exc
        except OSError as exc:
            raise ModelError("Ollama embedding connection failed.") from exc
        except (ValueError, KeyError, TypeError, UnicodeDecodeError, OverflowError) as exc:
            raise ModelError("Ollama returned invalid embeddings.") from exc

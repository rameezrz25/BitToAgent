"""Small OpenAI Responses API client for text chat."""

import json
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bittoagent.errors import ModelError

OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"


class OpenAIClient:
    def __init__(self, api_key: str, model: str, timeout: float = 60.0):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key or not self.api_key.strip():
            raise ModelError("Set OPENAI_API_KEY to use the OpenAI provider.")
        payload = json.dumps({"model": self.model, "input": messages, "store": False}).encode("utf-8")
        request = Request(OPENAI_RESPONSES_URL, data=payload, headers={"Content-Type": "application/json"})
        request.add_unredirected_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.load(response)
            if result.get("status") != "completed":
                raise ValueError("Response not completed")
            parts = [part["text"] for item in result["output"] if item.get("type") == "message" for part in item["content"] if part.get("type") == "output_text"]
            if not parts or not all(isinstance(part, str) for part in parts):
                raise ValueError("No text in response")
            answer = "".join(parts)
            if not answer.strip():
                raise ValueError("Empty response")
            return answer
        except HTTPError as exc:
            raise ModelError(f"OpenAI returned HTTP {exc.code}; check credentials, model access and usage limits.") from exc
        except (TimeoutError, socket.timeout) as exc:
            raise ModelError("OpenAI request timed out.") from exc
        except URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise ModelError("OpenAI request timed out.") from exc
            raise ModelError("Cannot connect to OpenAI.") from exc
        except OSError as exc:
            raise ModelError("OpenAI connection failed.") from exc
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeDecodeError) as exc:
            raise ModelError("OpenAI returned an invalid or incomplete response.") from exc

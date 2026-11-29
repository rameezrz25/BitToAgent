"""Text-chat adapters for Anthropic and compatible HTTP APIs."""

import ipaddress
import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from bittoagent.errors import ModelError

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"


def compatible_url(base_url: str) -> str:
    """Require TLS for remote services, permitting plain HTTP only on loopback."""
    try:
        parts = urlsplit(base_url)
        host = parts.hostname
        port = parts.port  # Validate the port even though it is not otherwise used.
        del port
        if not host or parts.username is not None or parts.password is not None or parts.query or parts.fragment:
            raise ValueError
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host.lower() == "localhost"
        if parts.scheme != "https" and not (parts.scheme == "http" and loopback):
            raise ValueError
        return base_url.rstrip("/") + "/chat/completions"
    except ValueError as exc:
        raise ModelError("Endpoint must be an HTTPS base URL, or HTTP on localhost; omit credentials, query and fragment.") from exc


def send_json(url: str, payload: dict, headers: dict[str, str], timeout: float, name: str) -> dict:
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    for key, value in headers.items():
        request.add_unredirected_header(key, value)
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
        if not isinstance(result, dict):
            raise ValueError("Expected an object")
        return result
    except HTTPError as exc:
        raise ModelError(f"{name} returned HTTP {exc.code}; check credentials, model and usage limits.") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise ModelError(f"{name} request timed out.") from exc
    except URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise ModelError(f"{name} request timed out.") from exc
        raise ModelError(f"Cannot connect to {name}.") from exc
    except OSError as exc:
        raise ModelError(f"{name} connection failed.") from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise ModelError(f"{name} returned an invalid response.") from exc


class CompatibleClient:
    def __init__(self, base_url: str, model: str, api_key: str, timeout: float = 60.0, require_key: bool = True):
        self.url = compatible_url(base_url)
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.require_key = require_key

    def chat(self, messages: list[dict[str, str]]) -> str:
        if self.require_key and not self.api_key.strip():
            raise ModelError("The selected API key environment variable is empty or missing.")
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key.strip() else {}
        result = send_json(self.url, {"model": self.model, "messages": messages, "stream": False}, headers, self.timeout, "Provider")
        try:
            content = result["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError
            return content
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelError("Provider returned an invalid or empty text response.") from exc


class AnthropicClient:
    def __init__(self, model: str, api_key: str, timeout: float = 60.0):
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key.strip():
            raise ModelError("Set ANTHROPIC_API_KEY to use the Anthropic provider.")
        body = {"model": self.model, "messages": [message for message in messages if message["role"] != "system"], "max_tokens": 1024}
        system = [message["content"] for message in messages if message["role"] == "system"]
        if system:
            body["system"] = "\n".join(system)
        result = send_json(ANTHROPIC_URL, body, {"Authorization": f"Bearer {self.api_key}", "anthropic-version": "2026-10-21"}, self.timeout, "Anthropic")
        try:
            parts = [block["text"] for block in result["content"] if block.get("type") == "text"]
            if not parts or not all(isinstance(part, str) for part in parts):
                raise ValueError
            answer = "".join(parts)
            if not answer.strip():
                raise ValueError
            return answer
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise ModelError("Anthropic returned an invalid or empty text response.") from exc

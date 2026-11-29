"""Command-line interface for BitToAgent."""

import argparse
import os
import sys
from typing import Protocol

from bittoagent.errors import ModelError
from bittoagent.ollama import OllamaClient
from bittoagent.openai_client import OpenAIClient
from bittoagent.providers import AnthropicClient, CompatibleClient

MAX_TURNS = 10


class ChatClient(Protocol):
    def chat(self, messages: list[dict[str, str]]) -> str: ...


def positive_timeout(value: str) -> float:
    try:
        number = float(value)
        if not 0 < number < float("inf"):
            raise ValueError
        return number
    except ValueError as exc:
        raise argparse.ArgumentTypeError("timeout must be a positive number") from exc


def chat(client: ChatClient, question: str | None) -> int:
    messages: list[dict[str, str]] = []
    while True:
        if question is None:
            try:
                prompt = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            if prompt.lower() in {"/quit", "/exit"}:
                return 0
            if not prompt:
                continue
        else:
            prompt = question.strip()
            if not prompt:
                print("Question must not be empty.", file=sys.stderr)
                return 2

        messages.append({"role": "user", "content": prompt})
        try:
            answer = client.chat(messages)
        except ModelError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(answer)
        messages.append({"role": "assistant", "content": answer})
        messages = messages[-2 * MAX_TURNS :]
        if question is not None:
            return 0


def main() -> int:
    """Parse and run a command."""
    parser = argparse.ArgumentParser(prog="bittoagent", description="BitToAgent command-line interface")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("hello", help="Print a greeting")
    chat_parser = subparsers.add_parser("chat", help="Chat with a local or hosted model")
    chat_parser.add_argument("question", nargs="?", help="Ask one question; omit for interactive chat")
    chat_parser.add_argument("--provider", choices=("ollama", "openai", "anthropic", "compatible"), default="ollama")
    chat_parser.add_argument("--model", help="Model name (required for hosted providers)")
    chat_parser.add_argument("--endpoint", help="Ollama URL or OpenAI-compatible API base URL")
    chat_parser.add_argument("--api-key-env", help="Environment variable holding the compatible provider API key (default: BTA_API_KEY)")
    chat_parser.add_argument("--no-api-key", action="store_true", help="Use a compatible endpoint without authentication")
    chat_parser.add_argument("--timeout", type=positive_timeout, default=60.0, help="Request timeout in seconds")
    args = parser.parse_args()

    if args.command == "hello":
        print("Hello from BitToAgent!")
        return 0
    if args.provider != "compatible" and (args.api_key_env or args.no_api_key):
        chat_parser.error("--api-key-env and --no-api-key apply only to compatible providers")
    if args.api_key_env and args.no_api_key:
        chat_parser.error("--api-key-env and --no-api-key cannot be used together")
    if args.provider != "ollama" and not args.model:
        chat_parser.error("--model is required for hosted providers")
    if args.provider == "openai":
        if not args.model:
            chat_parser.error("--model is required for the OpenAI provider")
        if args.endpoint:
            chat_parser.error("--endpoint is supported only for Ollama")
        client: ChatClient = OpenAIClient(os.environ.get("OPENAI_API_KEY", ""), args.model, args.timeout)
    elif args.provider == "anthropic":
        if args.endpoint:
            chat_parser.error("--endpoint is not supported for Anthropic")
        client = AnthropicClient(args.model, os.environ.get("ANTHROPIC_API_KEY", ""), args.timeout)
    elif args.provider == "compatible":
        if not args.endpoint:
            chat_parser.error("--endpoint is required for compatible providers")
        try:
            api_key = "" if args.no_api_key else os.environ.get(args.api_key_env or "BTA_API_KEY", "")
            client = CompatibleClient(args.endpoint, args.model, api_key, args.timeout, not args.no_api_key)
        except ModelError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
    else:
        client = OllamaClient(args.endpoint or "http://127.0.0.1:11434", args.model or "llama3.2:latest", args.timeout)
    return chat(client, args.question)

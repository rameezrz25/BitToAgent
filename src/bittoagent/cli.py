"""Command-line interface for BitToAgent."""

import argparse
import os
import sys
from typing import Protocol

from bittoagent.errors import ModelError
from bittoagent.ollama import OllamaClient
from bittoagent.openai_client import OpenAIClient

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
    chat_parser = subparsers.add_parser("chat", help="Chat using Ollama or OpenAI")
    chat_parser.add_argument("question", nargs="?", help="Ask one question; omit for interactive chat")
    chat_parser.add_argument("--provider", choices=("ollama", "openai"), default="ollama")
    chat_parser.add_argument("--model", help="Model name (required for OpenAI)")
    chat_parser.add_argument("--endpoint", help="Ollama server URL")
    chat_parser.add_argument("--timeout", type=positive_timeout, default=60.0, help="Request timeout in seconds")
    args = parser.parse_args()

    if args.command == "hello":
        print("Hello from BitToAgent!")
        return 0
    if args.provider == "openai":
        if not args.model:
            chat_parser.error("--model is required for the OpenAI provider")
        if args.endpoint:
            chat_parser.error("--endpoint is supported only for Ollama")
        client: ChatClient = OpenAIClient(os.environ.get("OPENAI_API_KEY", ""), args.model, args.timeout)
    else:
        client = OllamaClient(args.endpoint or "http://127.0.0.1:11434", args.model or "llama3.2:latest", args.timeout)
    return chat(client, args.question)

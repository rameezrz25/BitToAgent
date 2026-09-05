"""Command-line interface for BitToAgent."""

import argparse
import os
import sys
from bittoagent.context import estimate_tokens, trim_history
from bittoagent.errors import ModelError
from bittoagent.model import ModelClient
from bittoagent.langchain_adapter import LangChainOllamaClient
from bittoagent.ollama import OllamaClient
from bittoagent.openai_client import OpenAIClient
from bittoagent.providers import AnthropicClient, CompatibleClient
from bittoagent.settings import InferenceSettings
from bittoagent.rag_cli import register_rag_parsers, run as run_rag

MAX_TURNS = 10


def positive_timeout(value: str) -> float:
    try:
        number = float(value)
        if not 0 < number < float("inf"):
            raise ValueError
        return number
    except ValueError as exc:
        raise argparse.ArgumentTypeError("timeout must be a positive number") from exc


def chat(client: ModelClient, question: str | None, context_budget: int = 32000, stream: bool = False, system_prompt: str | None = None, show_context_estimate: bool = False) -> int:
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}] if system_prompt and system_prompt.strip() else []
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
            messages = trim_history(messages, context_budget)
            if show_context_estimate:
                estimated = sum(estimate_tokens(message["content"]) for message in messages)
                print(f"Estimated context tokens (UTF-8 byte proxy, excludes overhead): {estimated}", file=sys.stderr)
            if stream and isinstance(client, OllamaClient):
                fragments = []
                iterator = client.stream(messages)
                try:
                    for fragment in iterator:
                        print(fragment, end="", flush=True)
                        fragments.append(fragment)
                finally:
                    iterator.close()
                answer = "".join(fragments)
                if not answer.strip():
                    raise ModelError("Ollama returned an empty streaming response.")
                print()
            else:
                answer = client.chat(messages)
        except (ModelError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("\nCancelled.", file=sys.stderr)
            return 130
        if not stream:
            print(answer)
        messages.append({"role": "assistant", "content": answer})
        if system_prompt and system_prompt.strip():
            messages = messages[:1] + messages[1:][-2 * MAX_TURNS :]
        else:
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
    chat_parser.add_argument("--provider", choices=("ollama", "langchain-ollama", "openai", "anthropic", "compatible"), default="ollama")
    chat_parser.add_argument("--model", help="Model name (required for hosted providers)")
    chat_parser.add_argument("--endpoint", help="Ollama URL or OpenAI-compatible API base URL")
    chat_parser.add_argument("--api-key-env", help="Environment variable holding the compatible provider API key (default: BTA_API_KEY)")
    chat_parser.add_argument("--no-api-key", action="store_true", help="Use a compatible endpoint without authentication")
    chat_parser.add_argument("--timeout", type=positive_timeout, default=60.0, help="Request timeout in seconds")
    chat_parser.add_argument("--context-budget", type=int, default=32000, help="Approximate context budget (UTF-8 bytes; not actual tokens)")
    chat_parser.add_argument("--temperature", type=float, help="Ollama sampling temperature (0 to 2)")
    chat_parser.add_argument("--max-output-tokens", type=int, help="Ollama output token limit")
    chat_parser.add_argument("--stream", action="store_true", help="Stream Ollama response fragments")
    chat_parser.add_argument("--system", help="Optional system instruction")
    chat_parser.add_argument("--show-context-estimate", action="store_true", help="Show approximate context usage on stderr")
    register_rag_parsers(subparsers)
    args = parser.parse_args()

    if args.command == "hello":
        print("Hello from BitToAgent!")
        return 0
    if args.command in {"ingest", "ask"}:
        return run_rag(args)
    if args.context_budget <= 0:
        chat_parser.error("--context-budget must be positive")
    try:
        settings = InferenceSettings(args.temperature, args.max_output_tokens)
    except ValueError as exc:
        chat_parser.error(str(exc))
    if args.provider != "ollama" and (args.temperature is not None or args.max_output_tokens is not None):
        chat_parser.error("--temperature and --max-output-tokens are currently supported only for Ollama")
    if args.stream and args.provider != "ollama":
        chat_parser.error("--stream is currently supported only for Ollama")
    if args.provider != "compatible" and (args.api_key_env or args.no_api_key):
        chat_parser.error("--api-key-env and --no-api-key apply only to compatible providers")
    if args.api_key_env and args.no_api_key:
        chat_parser.error("--api-key-env and --no-api-key cannot be used together")
    if args.provider not in ("ollama", "langchain-ollama") and not args.model:
        chat_parser.error("--model is required for hosted providers")
    if args.provider == "langchain-ollama":
        try:
            client: ModelClient = LangChainOllamaClient(args.model or "llama3.2:latest", args.endpoint or "http://127.0.0.1:11434", args.timeout)
        except ModelError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
    elif args.provider == "openai":
        if not args.model:
            chat_parser.error("--model is required for the OpenAI provider")
        if args.endpoint:
            chat_parser.error("--endpoint is supported only for Ollama")
        client = OpenAIClient(os.environ.get("OPENAI_API_KEY", ""), args.model, args.timeout)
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
        client = OllamaClient(args.endpoint or "http://127.0.0.1:11434", args.model or "llama3.2:latest", args.timeout, settings)
    return chat(client, args.question, args.context_budget, args.stream, args.system, args.show_context_estimate)

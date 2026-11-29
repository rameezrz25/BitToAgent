"""Command-line interface for BitToAgent."""

import argparse


def main() -> None:
    """Parse and run a command."""
    parser = argparse.ArgumentParser(prog="bittoagent", description="BitToAgent command-line interface")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("hello", help="Print a greeting")
    args = parser.parse_args()

    if args.command == "hello":
        print("Hello from BitToAgent!")

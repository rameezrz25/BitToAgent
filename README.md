# BitToAgent
An open-source, hands-on Agentic AI learning and development framework for system software, embedded and semiconductor engineers, covering local LLMs, RAG, MCP, LangChain, LangGraph, agent harnesses, security, guardrails, evaluations and observability through practical projects.

## Project status

This repository is at the initial skeleton stage. The first planned application is a local command-line chat client. The CLI currently supports a greeting; model integration is planned for later tickets.

## Repository structure

```text
BitToAgent/
├── AGENTS.md              # Guidance for contributors and coding agents
├── LICENSE                # Apache License 2.0
├── README.md
├── pyproject.toml         # Package and development dependencies
└── src/
    └── bittoagent/        # Python package
```

## Development setup

Python 3.11 or newer and pip are required. Open the repository root in any editor or terminal, then create a virtual environment:

```sh
python3 -m venv .venv
```

Activate it using `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\activate` in Windows Command Prompt (`.venv\Scripts\Activate.ps1` in PowerShell). Install the package and its pinned direct development dependencies:

```sh
python -m pip install -e ".[dev]"
python -c "import bittoagent; print(bittoagent.__file__)"
```

The displayed path should point to `src/bittoagent`. Editable installation uses the source files directly, so changes are available without reinstalling. The pytest version is pinned; transitive and build dependencies are not locked.

Run the CLI and tests from the activated environment:

```sh
bittoagent hello
python -m pytest
```

The command prints `Hello from BitToAgent!`. It uses Python's standard `argparse` module and does not need a model. The test runs the installed command without network access; CI downloads Python and dependencies during setup.

## License

Distributed under the Apache License 2.0; see [LICENSE](LICENSE).

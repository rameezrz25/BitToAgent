# BitToAgent
An open-source, hands-on Agentic AI learning and development framework for system software, embedded and semiconductor engineers, covering local LLMs, RAG, MCP, LangChain, LangGraph, agent harnesses, security, guardrails, evaluations and observability through practical projects.

## Project status

This repository is at the initial skeleton stage. The first planned application is a local command-line chat client. The Python package can be installed for development; the CLI is planned for BTA-003.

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

The displayed path should point to `src/bittoagent`. Editable installation uses the source files directly, so changes are available without reinstalling. Run `python -m pytest` once tests are added in BTA-004. The pytest version is pinned; transitive and build dependencies are not locked.

## License

Distributed under the Apache License 2.0; see [LICENSE](LICENSE).

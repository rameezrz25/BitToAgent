# Contributing

Contributions, bug reports, and documentation improvements are welcome. Check existing issues before starting and keep each change focused on its issue. For larger changes, discuss scope in an issue first.

## Setup and checks

Follow the Python version and editable-install instructions in [README.md](README.md). Run `python -m pytest` locally. Tests use mocks and do not require a model server or API key. For a change that touches local inference, also describe any relevant manual Ollama checks and their results.

## Branches and pull requests

1. Create a branch from the latest `main` and push it to a separate remote branch.
2. Use commit subjects and PR titles such as `BTA-123: Short action`. For multiple tickets, use `BTA-123, BTA-124: Short action`. Git-generated merge and revert messages may use their default format.
3. Describe the change, checks actually run, and limitations. Link issues using GitHub references such as `Closes #123`.
4. Review the change and address feedback before merging. The PR title format check runs automatically; the milestone test workflow is optional and started manually.

Never commit API keys, private data, virtual environments, generated files, or proprietary material. Report security vulnerabilities using [SECURITY.md](SECURITY.md), rather than a public issue.

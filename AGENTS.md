# Contributor and coding agent guidance

- Keep changes focused on the requested issue and preserve existing work.
- Read the README and relevant code before making changes.
- Prefer portable Python and standard command-line workflows over editor-specific requirements.
- Add appropriate checks and document how to run them when functionality is introduced.
- Do not commit secrets, private data, virtual environments, or generated files.
- Do not introduce tool execution or external services without the controls and approval appropriate to the task.
- Explain changes, checks performed, and any limitations in the pull request.
- Use `BTA-123: Short action` for commit subjects and pull request titles. For multiple tickets, use `BTA-123, BTA-124: Short action`. Include the relevant GitHub issue-closing references in the pull request description. Git-generated merge and revert messages may use Git's default format.

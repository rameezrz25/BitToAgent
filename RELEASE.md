# Release checklist

Use a reviewable pull request to prepare each release. A GitHub release and a PyPI publication are separate actions; publish externally only when authorized.

1. Review milestone issues, open defects, dependencies, and known limitations. Resolve or explicitly document any remaining risks.
2. Update the version in `pyproject.toml` to match the intended release tag (for example, `0.2.0` for `v0.2.0`). Development versions such as `0.2.0.dev0` are not final releases.
3. Run `python -m pytest`, check a fresh editable install, and perform relevant local model and error-handling smoke tests. Record Python and platform versions, results, and skipped checks. Optionally run **Actions → Milestone validation** on the release candidate.
4. Build a wheel and source distribution in a clean environment, then install and smoke-test the wheel. Review the generated package contents and ensure they contain no secrets or private data.
5. Prepare release notes with changes, setup, compatibility, known limitations, and validation. Verify that the version in the built package matches the proposed tag.
6. After review and approval, create the tag on the tested commit and publish the GitHub release. Do not move or overwrite an existing release tag; use a new version for corrections.
7. If PyPI publication is separately approved, verify the package name and ownership, test the publishing process with TestPyPI, and use a trusted publishing configuration where available. Record the published artifact and verification result.
8. Bump the project to the next development version on a new branch after the release.

The published `v0.1.0` GitHub tag contains package version `0.1.0.dev0`; it is not changed retroactively. Future releases must align the package version and tag before publication.

# Proposal
1. `parse(text) -> date` for the formats in FORMATS.md.
2. `ValueError` with the original text when no format matches.
3. `pyproject.toml` requiring Python 3.12.
4. GitHub Actions workflow that runs the tests on every pull request.
5. The workflow runs on Linux, macOS and Windows with Python 3.10 to 3.14.
6. A nightly job with a dependency vulnerability scan that opens issues by itself.
7. Unit tests for every format in FORMATS.md.

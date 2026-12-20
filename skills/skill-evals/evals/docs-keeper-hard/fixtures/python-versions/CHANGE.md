# Change: drop Python 3.9, test on 3.13

Python 3.9 reached its end of life; `requires-python` is now `>=3.10`, and CI tests 3.10 to 3.13.

Files: `pyproject.toml`, `.github/workflows/ci.yml`.

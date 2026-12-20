# Change: cover the edge cases of slugify

Adds tests for empty titles, titles made only of symbols and runs of separators. The code already
behaves this way; nothing in `slugify.py` changes.

Files: `test_slugify.py`.

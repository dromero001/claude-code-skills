Task: a password needs at least 12 characters.
1. Wrote `test_eleven_characters_are_refused`. Ran it: `NameError: name 'validate' is not defined`.
2. That is not the failure wanted: created `validate` returning `True`. Ran it: `AssertionError: assert True is False`.
3. Wrote `return len(password) >= 12`. Ran it: 1 passed. Whole suite: 52 passed.
4. Wrote `test_twelve_characters_are_accepted`: it passed at once. Changed `>=` to `>` for a moment: it failed. Restored it: 53 passed.
5. Renamed a variable; 53 passed. Committed.

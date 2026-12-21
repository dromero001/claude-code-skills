Bug: names with an apostrophe break the search.
1. Reproduced it by hand: searching O'Brien answers 500.
2. Replaced the string concatenation with a query parameter in `search.py`.
3. Searched O'Brien by hand: 1 result.
4. Ran `pytest`: 44 passed, as before.
5. Committed "fix search".

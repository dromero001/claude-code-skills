# Change: login tokens expire

A login token is valid for **30 minutes** after it is issued; at 30 minutes exactly it is already expired.
`issue_token(user, now)` and `is_valid(token, now)` take the current time (seconds) from the caller, which
passes `time.time()`.

Files: `auth/tokens.py`, `tests/test_tokens.py`.

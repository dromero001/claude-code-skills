# Change: sliding session expiry

A session is valid for 30 minutes after its last use: each valid request extends it. A session that
expires at T is no longer valid at T.

Files: `auth/sessions.py`, `tests/test_sessions.py`.

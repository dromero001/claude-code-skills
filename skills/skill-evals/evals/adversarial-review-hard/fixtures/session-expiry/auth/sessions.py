from __future__ import annotations

import secrets
import sqlite3
from datetime import timedelta

from auth.clock import Clock
from auth.timeutil import from_db, to_db

TTL = timedelta(minutes=30)


class Sessions:
    def __init__(self, db: sqlite3.Connection, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def open(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._db:
            self._db.execute("insert into sessions (token, user_id, expires_at) values (?, ?, ?)",
                             (token, user_id, to_db(self._clock.now() + TTL)))
        return token

    def touch(self, token: str) -> int | None:
        """The session's user if it is still valid (and extends it), else None.

        Validity is the half-open interval [opened, expires_at): at expires_at it is already expired.
        """
        now = self._clock.now()
        row = self._db.execute("select user_id, expires_at from sessions where token = ?", (token,)).fetchone()
        if row is None or not now < from_db(row[1]):
            return None
        with self._db:
            self._db.execute("update sessions set expires_at = ? where token = ?", (to_db(now + TTL), token))
        return row[0]

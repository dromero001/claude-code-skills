from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timezone
from typing import Protocol

log = logging.getLogger(__name__)


class Mailer(Protocol):
    def welcome(self, email: str) -> None: ...


class EmailTaken(Exception):
    pass


class SignUp:
    def __init__(self, db: sqlite3.Connection, mailer: Mailer) -> None:
        self._db = db
        self._mailer = mailer

    def __call__(self, email: str) -> int:
        try:
            with self._db:
                cur = self._db.execute(
                    "insert into users (email, created_at) values (?, ?)",
                    (email, datetime.now(timezone.utc).isoformat()),
                )
        except sqlite3.IntegrityError as exc:
            raise EmailTaken(email) from exc
        user_id = cur.lastrowid
        try:
            with self._db:
                self._db.execute("insert into wallets (user_id, balance_cents) values (?, 0)", (user_id,))
        except Exception:
            log.warning("could not create wallet for user %s", user_id)
        self._mailer.welcome(email)
        return user_id

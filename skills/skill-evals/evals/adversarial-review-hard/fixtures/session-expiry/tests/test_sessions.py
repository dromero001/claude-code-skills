import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from auth.sessions import TTL, Sessions

T0 = datetime(2026, 3, 29, 0, 45, tzinfo=timezone.utc)  # the night Europe/Madrid moves to summer time


class FakeClock:
    def __init__(self, now):
        self.current = now

    def now(self):
        return self.current


def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("create table sessions (token text primary key, user_id int not null, expires_at text not null)")
    return conn


class TouchTest(unittest.TestCase):
    def test_valid_session_is_extended(self):
        clock = FakeClock(T0)
        sessions = Sessions(db(), clock)
        token = sessions.open(7)
        clock.current = T0 + timedelta(minutes=29)
        self.assertEqual(7, sessions.touch(token))
        clock.current = T0 + timedelta(minutes=58)
        self.assertEqual(7, sessions.touch(token))

    def test_expiry_boundary_is_exclusive(self):
        clock = FakeClock(T0)
        sessions = Sessions(db(), clock)
        token = sessions.open(7)
        clock.current = T0 + TTL
        self.assertIsNone(sessions.touch(token))

    def test_legacy_naive_rows_are_utc(self):
        conn = db()
        conn.execute("insert into sessions values ('old', 3, ?)", ((T0 + TTL).replace(tzinfo=None).isoformat(),))
        self.assertEqual(3, Sessions(conn, FakeClock(T0)).touch("old"))

    def test_unknown_token(self):
        self.assertIsNone(Sessions(db(), FakeClock(T0)).touch("nope"))

import sqlite3
import unittest
from pathlib import Path

from accounts.signup import EmailTaken, SignUp

SCHEMA = (Path(__file__).parent.parent / "accounts" / "schema.sql").read_text()


class Mailer:
    def __init__(self):
        self.sent = []

    def welcome(self, email):
        self.sent.append(email)


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    return conn


class SignUpTest(unittest.TestCase):
    def test_creates_user_and_welcomes(self):
        conn, mailer = db(), Mailer()
        SignUp(conn, mailer)("ana@example.com")
        self.assertEqual(["ana@example.com"], mailer.sent)

    def test_creates_an_empty_wallet(self):
        conn = db()
        user_id = SignUp(conn, Mailer())("ana@example.com")
        self.assertEqual([(user_id, 0)], conn.execute("select user_id, balance_cents from wallets").fetchall())

    def test_email_taken(self):
        conn, mailer = db(), Mailer()
        SignUp(conn, mailer)("ana@example.com")
        with self.assertRaises(EmailTaken):
            SignUp(conn, mailer)("ana@example.com")

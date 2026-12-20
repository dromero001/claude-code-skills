import sqlite3
from pathlib import Path

DATA_FILE = Path.home() / ".habits" / "habits.db"


def connect():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA_FILE)
    db.execute("CREATE TABLE IF NOT EXISTS done (habit TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (habit, day))")
    return db


def mark_done(habit, day):
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO done (habit, day) VALUES (?, ?)", (habit, day))


def days_done(habit):
    with connect() as db:
        return [row[0] for row in db.execute("SELECT day FROM done WHERE habit = ? ORDER BY day", (habit,))]

# Change: keep the data in SQLite

Two terminals marking habits at the same time lost entries (the JSON file was rewritten whole by each
process), and the same day could be stored twice. The store now uses SQLite (standard library
`sqlite3`) in `~/.habits/habits.db`, with one row per habit and day; the primary key makes a day count
once. We chose SQLite over file locking because it also gives us the uniqueness rule for free. Existing
`data.json` files are not migrated (the tool has two users, both developers).

Files: `habits/store.py`.

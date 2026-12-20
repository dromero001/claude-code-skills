def push(db, job):
    db.execute('INSERT INTO jobs VALUES (?)', (job,))

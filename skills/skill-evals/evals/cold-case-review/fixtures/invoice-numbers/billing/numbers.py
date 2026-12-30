def next_number(connection, year):
    """Call it inside the transaction that inserts the invoice."""
    connection.execute("INSERT INTO invoice_counter (year, last) VALUES (?, 0) ON CONFLICT (year) DO NOTHING", (year,))
    connection.execute("UPDATE invoice_counter SET last = last + 1 WHERE year = ?", (year,))
    last = connection.execute("SELECT last FROM invoice_counter WHERE year = ?", (year,)).fetchone()[0]
    return "%d-%05d" % (year, last)

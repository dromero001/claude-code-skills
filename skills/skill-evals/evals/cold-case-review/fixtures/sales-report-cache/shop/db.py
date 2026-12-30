import sqlite3


def rows(query, *values):
    connection = sqlite3.connect("shop.db")
    connection.row_factory = sqlite3.Row
    return connection.execute(query, values).fetchall()

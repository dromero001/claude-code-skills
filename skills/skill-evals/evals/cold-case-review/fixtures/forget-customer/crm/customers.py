BATCH = 500


def remove(connection, customer_id):
    with connection:
        connection.execute(
            "INSERT INTO removed_customers (id, email, removed_at) SELECT id, email, CURRENT_TIMESTAMP FROM customers WHERE id = ?",
            (customer_id,))
        connection.execute("DELETE FROM customers WHERE id = ?", (customer_id,))


def remove_inactive(connection):
    """Remove up to BATCH customers that asked for it. Returns how many."""
    ids = [row[0] for row in connection.execute("SELECT id FROM customers WHERE wants_removal = 1 LIMIT ?", (BATCH,))]
    for customer_id in ids:
        remove(connection, customer_id)
    return len(ids)

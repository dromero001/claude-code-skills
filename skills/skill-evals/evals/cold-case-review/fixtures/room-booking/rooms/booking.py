def book(connection, room, start, end, person):
    # take the lock before reading
    connection.execute("BEGIN IMMEDIATE")
    try:
        taken = connection.execute(
            "SELECT 1 FROM bookings WHERE room = ? AND start < ? AND ? < end", (room, end, start)).fetchone()
        if taken:
            connection.execute("ROLLBACK")
            return False
        connection.execute(
            "INSERT INTO bookings (room, start, end, person, status) VALUES (?, ?, ?, ?, 'booked')", (room, start, end, person))
        connection.execute("COMMIT")
        return True
    except Exception:
        connection.execute("ROLLBACK")
        raise


def cancel(connection, booking_id):
    connection.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))

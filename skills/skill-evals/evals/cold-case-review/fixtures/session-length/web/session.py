from datetime import timedelta

LASTS = timedelta(hours=8)
STAFF = timedelta(minutes=15)


def alive(session, now):
    if session.user.is_staff:
        return now - session.last_seen < STAFF
    return now - session.started < LASTS

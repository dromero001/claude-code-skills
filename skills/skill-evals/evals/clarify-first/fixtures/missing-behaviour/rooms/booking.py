class Booked(Exception):
    pass


def book(calendar, room, start, end, person):
    if calendar.overlaps(room, start, end):
        raise Booked(room)
    calendar.add(room, start, end, person)

"""When a period ends."""
import calendar
from datetime import date


def next_renewal(day, period):
    """The same day of the next month or year, or the last one of that month if it has no such day."""
    months = 12 if period == "year" else 1
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last))


def days_left(today, renews_on):
    return max(0, (renews_on - today).days)

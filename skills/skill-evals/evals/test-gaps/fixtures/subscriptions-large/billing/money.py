"""Amounts are whole cents of a euro."""


def percent(cents, rate):
    """`rate` per cent of an amount; half a cent rounds up."""
    return (cents * rate + 50) // 100


def text(cents):
    sign = "-" if cents < 0 else ""
    euros, rest = divmod(abs(cents), 100)
    return f"{sign}{euros}.{rest:02d} EUR"

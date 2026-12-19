"""Money is kept in integer cents everywhere; this module is the only place that turns it into text."""

_SYMBOLS = {"EUR": "€", "USD": "$", "GBP": "£"}


def format_amount(cents: int, currency: str = "EUR") -> str:
    """12345 -> '123,45 €', 123456789 -> '1.234.567,89 €' (Spanish style: comma decimals, dot thousands)."""
    sign = "-" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    grouped = f"{whole:,}".replace(",", ".")
    return f"{sign}{grouped},{rest:02d} {_SYMBOLS[currency]}"

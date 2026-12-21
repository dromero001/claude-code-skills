from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def line_amount(kilos, price_per_kilo):
    return (kilos * price_per_kilo).quantize(CENT, ROUND_HALF_UP)


def total(lines):
    """Sum of the rounded lines (see docs/rounding.md)."""
    return sum((line_amount(k, p) for k, p in lines), Decimal("0.00"))

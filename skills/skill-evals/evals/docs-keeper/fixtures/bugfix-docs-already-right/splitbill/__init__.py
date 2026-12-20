from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def share(total, people):
    total = Decimal(str(total))
    each = (total / people).quantize(CENT, rounding=ROUND_HALF_UP)
    shares = [each] * people
    shares[0] += total - sum(shares)
    return shares

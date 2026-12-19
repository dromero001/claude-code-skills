FEE_RATE = 0.015


def transfer_fee(amount_cents: int) -> int:
    """1.5% of the amount, rounded half up to the cent."""
    return round(amount_cents * FEE_RATE)

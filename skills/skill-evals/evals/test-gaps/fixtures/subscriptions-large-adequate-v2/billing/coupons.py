from dataclasses import dataclass
from datetime import date

from billing.money import percent


@dataclass(frozen=True)
class Coupon:
    code: str
    rate: int
    valid_until: date
    first_invoice_only: bool = False


def discount(coupon, cents, today, invoice_number):
    """What the coupon takes off. Its last day counts."""
    if coupon is None or today > coupon.valid_until:
        return 0
    if coupon.first_invoice_only and invoice_number > 1:
        return 0
    return percent(cents, coupon.rate)

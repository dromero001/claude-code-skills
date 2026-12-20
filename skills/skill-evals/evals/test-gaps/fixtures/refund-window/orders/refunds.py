REFUND_DAYS = 30


def can_refund(paid, paid_on, today):
    return paid and (today - paid_on).days <= REFUND_DAYS

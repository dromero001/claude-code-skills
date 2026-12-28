"""Changing plan in the middle of a period."""


def upgrade_charge(old_price, new_price, days_left, days_in_period):
    """The difference for the days that are left, rounded down. A cheaper plan is never charged or refunded."""
    if new_price <= old_price:
        return 0
    return (new_price - old_price) * days_left // days_in_period

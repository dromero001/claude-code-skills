from datetime import date

from billing.subscription import Subscription


class FakeGateway:
    """Remembers the charges and answers what it is told."""

    def __init__(self, error=None):
        self.error = error
        self.charges = []

    def charge(self, customer, cents, key):
        self.charges.append((customer, cents, key))
        if self.error:
            raise self.error


def subscription(**changes):
    values = dict(id="S1", customer="Ada", plan_code="basic", period="month", country="ES",
                  started_on=date(2026, 3, 10), renews_on=date(2026, 4, 10))
    values.update(changes)
    return Subscription(**values)

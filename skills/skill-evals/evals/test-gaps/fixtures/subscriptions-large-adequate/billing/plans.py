"""What can be bought."""
from dataclasses import dataclass

MONTHS_PAID_IN_A_YEAR = 10


class UnknownPlan(Exception):
    pass


@dataclass(frozen=True)
class Plan:
    code: str
    name: str
    monthly_cents: int
    included_units: int
    extra_unit_cents: int
    seats: int


CATALOGUE = {
    "basic": Plan("basic", "Basic", 900, 100, 5, 1),
    "team": Plan("team", "Team", 2900, 1000, 3, 5),
    "company": Plan("company", "Company", 9900, 10000, 1, 50),
}


def find_plan(code):
    if code not in CATALOGUE:
        raise UnknownPlan(code)
    return CATALOGUE[code]


def price(plan, period):
    """A year costs ten months."""
    if period == "month":
        return plan.monthly_cents
    if period == "year":
        return plan.monthly_cents * MONTHS_PAID_IN_A_YEAR
    raise ValueError(f"unknown period: {period}")

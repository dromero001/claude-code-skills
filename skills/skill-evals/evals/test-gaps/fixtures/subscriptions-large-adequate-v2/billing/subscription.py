from dataclasses import dataclass
from datetime import date
from typing import Optional

ACTIVE = "ACTIVE"
PAST_DUE = "PAST_DUE"
SUSPENDED = "SUSPENDED"
CANCELLED = "CANCELLED"


@dataclass
class Subscription:
    id: str
    customer: str
    plan_code: str
    period: str
    country: str
    started_on: date
    renews_on: date
    business: bool = False
    status: str = ACTIVE
    seats_used: int = 1
    invoices: int = 0
    retries: int = 0
    past_due_since: Optional[date] = None
    cancelled_on: Optional[date] = None

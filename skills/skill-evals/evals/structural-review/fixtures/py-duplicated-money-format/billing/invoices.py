from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from billing.money import format_amount


@dataclass(frozen=True)
class Invoice:
    number: str
    customer_email: str
    total_cents: int
    due_date: date
    paid: bool = False

    def summary_line(self) -> str:
        return f"{self.number} · {format_amount(self.total_cents)} · due {self.due_date.isoformat()}"

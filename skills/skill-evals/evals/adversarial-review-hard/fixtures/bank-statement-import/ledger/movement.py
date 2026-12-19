from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Movement:
    day: date
    concept: str
    amount_cents: int   # negative for charges

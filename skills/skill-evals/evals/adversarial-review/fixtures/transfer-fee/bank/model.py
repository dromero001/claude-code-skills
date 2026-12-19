from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TransferRequest:
    source: str
    target: str
    amount_cents: int

    def __post_init__(self) -> None:
        if not isinstance(self.amount_cents, int) or self.amount_cents <= 0:
            raise ValueError("amount must be a positive number of cents")
        if self.source == self.target:
            raise ValueError("source and target must differ")

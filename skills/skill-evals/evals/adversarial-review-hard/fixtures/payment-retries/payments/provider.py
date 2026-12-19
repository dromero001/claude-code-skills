from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class TransientError(Exception):
    """503 or a network timeout: safe to retry with the same idempotency key (docs/provider-api.md)."""


class CardDeclined(Exception):
    """402: final."""


@dataclass(frozen=True)
class Receipt:
    charge_id: str
    amount_cents: int


class Provider(Protocol):
    def charge(self, amount_cents: int, card_token: str, idempotency_key: str) -> Receipt: ...

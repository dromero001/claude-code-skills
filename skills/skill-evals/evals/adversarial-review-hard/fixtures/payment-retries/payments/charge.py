from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Callable

from payments.provider import Provider, Receipt, TransientError


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    backoff_s: float = 0.5

    def __post_init__(self) -> None:
        if not 1 <= self.max_attempts <= 5:
            raise ValueError("max_attempts must be between 1 and 5")
        if not 0 < self.backoff_s <= 5:
            raise ValueError("backoff_s must be in (0, 5]")


def charge_with_retry(provider: Provider, amount_cents: int, card_token: str,
                      policy: RetryPolicy = RetryPolicy(),
                      sleep: Callable[[float], None] = time.sleep) -> Receipt:
    """Charges once, retrying transient failures with the same idempotency key, so a retry can never
    create a second charge (docs/provider-api.md). CardDeclined and any other error propagate at once."""
    key = uuid.uuid4().hex
    for attempt in range(1, policy.max_attempts + 1):
        try:
            return provider.charge(amount_cents, card_token, idempotency_key=key)
        except TransientError:
            if attempt == policy.max_attempts:
                raise
            sleep(policy.backoff_s * 2 ** (attempt - 1))
    raise AssertionError("unreachable: the loop returns or raises")

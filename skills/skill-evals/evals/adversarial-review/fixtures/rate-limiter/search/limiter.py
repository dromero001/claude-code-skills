from __future__ import annotations

import threading
import time
from typing import Callable


class TokenBucket:
    def __init__(self, capacity: int, rate: float, clock: Callable[[], float] = time.monotonic) -> None:
        if capacity < 1 or rate <= 0:
            raise ValueError("capacity must be >= 1 and rate > 0")
        self.capacity = capacity
        self.rate = rate
        self._clock = clock
        self._tokens = float(capacity)
        self._last_refill = clock()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        elapsed = self._clock() - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)

    def try_acquire(self) -> bool:
        with self._lock:
            self._refill()
            if self._tokens >= 1:
                self._tokens -= 1
                return True
            return False

    def retry_after(self) -> float:
        with self._lock:
            self._refill()
            missing = max(0.0, 1 - self._tokens)
            return missing / self.rate


class Limiter:
    """One bucket per API key."""

    def __init__(self, capacity: int, rate: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._make = lambda: TokenBucket(capacity, rate, clock)
        self._buckets: dict[str, TokenBucket] = {}
        self._lock = threading.Lock()

    def bucket(self, api_key: str) -> TokenBucket:
        with self._lock:
            if api_key not in self._buckets:
                self._buckets[api_key] = self._make()
            return self._buckets[api_key]

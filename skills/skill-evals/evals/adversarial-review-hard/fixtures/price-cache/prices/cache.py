from __future__ import annotations

import time
from typing import Awaitable, Callable

from prices.supplier import Price


class PriceCache:
    """Caches supplier prices per SKU for ttl_s seconds. Used from the single event loop only (README)."""

    def __init__(self, fetch: Callable[[str], Awaitable[Price]], ttl_s: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._fetch = fetch
        self._ttl_s = ttl_s
        self._clock = clock
        self._entries: dict[str, tuple[float, Price]] = {}

    async def get(self, sku: str) -> Price:
        entry = self._entries.get(sku)
        if entry is not None and self._clock() - entry[0] > self._ttl_s:
            return entry[1]
        price = await self._fetch(sku)
        self._entries[sku] = (self._clock(), price)
        return price

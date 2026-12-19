from __future__ import annotations

import asyncio

from prices.cache import PriceCache
from prices.supplier import fetch_price

_cache = PriceCache(fetch_price, ttl_s=300)


async def price_of(sku: str) -> int:
    return (await _cache.get(sku)).cents


async def serve() -> None:
    print(await price_of("ABC-1234"))
    await asyncio.sleep(0)

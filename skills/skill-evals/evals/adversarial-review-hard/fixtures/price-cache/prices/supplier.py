from __future__ import annotations

import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class Price:
    sku: str
    cents: int


async def fetch_price(sku: str) -> Price:
    await asyncio.sleep(0.3)  # stands in for the supplier's HTTP API
    return Price(sku, 1000 + sum(map(ord, sku)) % 500)

import asyncio
import unittest

from prices.cache import PriceCache
from prices.supplier import Price


class CountingSupplier:
    def __init__(self):
        self.calls = []

    async def __call__(self, sku):
        self.calls.append(sku)
        return Price(sku, 100 * len(self.calls))


class PriceCacheTest(unittest.TestCase):
    def test_returns_the_supplier_price(self):
        cache = PriceCache(CountingSupplier(), ttl_s=60, clock=lambda: 0.0)
        self.assertEqual(Price("A", 100), asyncio.run(cache.get("A")))

    def test_keys_are_independent(self):
        supplier = CountingSupplier()
        cache = PriceCache(supplier, ttl_s=60, clock=lambda: 0.0)
        asyncio.run(cache.get("A"))
        self.assertEqual(Price("B", 200), asyncio.run(cache.get("B")))
        self.assertEqual(["A", "B"], supplier.calls)

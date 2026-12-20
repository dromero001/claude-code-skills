import time


class PriceCache:
    def __init__(self, settings):
        self.ttl = settings["cache_ttl_seconds"]
        self.entries = {}

    def get(self, sku):
        hit = self.entries.get(sku)
        if hit and time.monotonic() - hit[1] < self.ttl:
            return hit[0]
        return None

    def put(self, sku, price):
        self.entries[sku] = (price, time.monotonic())

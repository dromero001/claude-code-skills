from shop.cache import Cache

RATES = {"EUR": 1.0, "USD": 1.1}
_cache = Cache(ttl_seconds=600)


def price(sku, base_cents, currency):
    cached = _cache.get(sku)
    if cached is not None:
        return cached
    value = round(base_cents * RATES[currency])
    _cache.put(sku, value)
    return value

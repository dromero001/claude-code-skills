# Change: cache supplier prices

The supplier's price API is slow (about 300 ms). Prices are cached per SKU for `ttl_s` seconds.

Files: `prices/cache.py` (new), `prices/service.py`, `tests/test_cache.py` (new).

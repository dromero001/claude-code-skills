# Change: say the unit in the name of the cache setting

Operators kept reading `cache_ttl` as minutes. The key is now `cache_ttl_seconds` (same meaning, same
default of 300). The old key is no longer read: configuration files must be updated.

Files: `config/default.yaml`, `priceproxy/settings.py`, `priceproxy/cache.py`.

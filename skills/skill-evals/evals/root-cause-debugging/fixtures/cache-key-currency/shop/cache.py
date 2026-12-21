import time


class Cache:
    def __init__(self, ttl_seconds, clock=time.monotonic):
        self._ttl, self._clock, self._data = ttl_seconds, clock, {}

    def get(self, key):
        value, at = self._data.get(key, (None, 0))
        return value if value is not None and self._clock() - at < self._ttl else None

    def put(self, key, value):
        self._data[key] = (value, self._clock())

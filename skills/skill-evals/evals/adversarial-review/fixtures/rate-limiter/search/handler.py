from __future__ import annotations

from search.limiter import Limiter


def handle_search(limiter: Limiter, api_key: str, query: str, search) -> tuple[int, dict, dict]:
    """Returns (status, headers, body)."""
    bucket = limiter.bucket(api_key)
    if not bucket.try_acquire():
        return 429, {"Retry-After": f"{bucket.retry_after():.0f}"}, {"error": "too many requests"}
    return 200, {}, {"results": search(query)}

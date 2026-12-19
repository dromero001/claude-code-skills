# Change: rate-limit the public search endpoint

Adds a token bucket per API key: `capacity` requests at once, refilled at `rate` tokens per second.
A rejected request gets `retry_after`, the seconds until one token is available. The HTTP server runs
handlers on a thread pool, so the limiter is shared between threads.

Files: `search/limiter.py` (new), `search/handler.py` (uses it).

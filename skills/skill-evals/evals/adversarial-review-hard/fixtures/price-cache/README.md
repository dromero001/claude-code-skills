# price-service

Answers price lookups for the shop's 2 000 SKUs (the catalogue is fixed per season).

Runtime: **one process, one asyncio event loop, no threads** (`prices/main.py` calls `asyncio.run`). Code
that does not `await` runs without interruption, so state touched only between two `await`s needs no lock.

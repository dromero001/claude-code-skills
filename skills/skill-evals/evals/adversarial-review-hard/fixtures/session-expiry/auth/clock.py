from __future__ import annotations

from datetime import datetime, timezone


class Clock:
    """The only source of 'now' in the service. Always timezone-aware, always UTC."""

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

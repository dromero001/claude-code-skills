from __future__ import annotations

from datetime import datetime, timezone


def to_db(moment: datetime) -> str:
    """Stored as ISO 8601 with offset, always in UTC: '2026-12-19T10:00:00+00:00'."""
    if moment.tzinfo is None:
        raise ValueError("naive datetimes are not stored")
    return moment.astimezone(timezone.utc).isoformat()


def from_db(text: str) -> datetime:
    """Inverse of to_db. Rows written before the offset was stored (naive) are UTC by convention."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)

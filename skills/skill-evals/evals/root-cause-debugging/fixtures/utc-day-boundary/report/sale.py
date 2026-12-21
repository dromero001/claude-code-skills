from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

SHOP = ZoneInfo("Europe/Madrid")


@dataclass
class Sale:
    at: datetime
    cents: int

    def day(self):
        return self.at.date()


def from_row(row):
    local = datetime.fromisoformat(row["sold_at"]).replace(tzinfo=SHOP)
    return Sale(local.astimezone(timezone.utc), int(row["cents"]))

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from typing import Iterable

from catalog.model import Product

SKU = re.compile(r"^[A-Z]{3}-\d{4,6}$")


@dataclass
class ImportResult:
    products: list[Product] = field(default_factory=list)
    rejected: list[tuple[int, str]] = field(default_factory=list)


def import_rows(lines: Iterable[str], eur_per_usd: float | None = None) -> ImportResult:
    result = ImportResult()
    seen: set[str] = set()
    for number, row in enumerate(csv.DictReader(lines), start=2):
        sku = (row.get("sku") or "").strip().upper()
        if not sku:
            result.rejected.append((number, "missing sku"))
            continue
        if not SKU.match(sku):
            result.rejected.append((number, f"bad sku {sku!r}"))
            continue
        if sku in seen:
            result.rejected.append((number, f"duplicate sku {sku}"))
            continue
        name = (row.get("name") or "").strip()
        if not name:
            result.rejected.append((number, "missing name"))
            continue
        if len(name) > 120:
            result.rejected.append((number, "name longer than 120 characters"))
            continue
        raw_price = (row.get("price") or "").strip().replace(",", ".")
        currency = (row.get("currency") or "EUR").strip().upper()
        try:
            price = float(raw_price)
            if price <= 0:
                result.rejected.append((number, "price must be positive"))
                continue
            if currency == "EUR":
                price_cents = round(price * 100)
            else:
                if currency == "USD":
                    if eur_per_usd is None:
                        result.rejected.append((number, "USD price but no exchange rate"))
                        continue
                    else:
                        if eur_per_usd <= 0:
                            result.rejected.append((number, "bad exchange rate"))
                            continue
                        price_cents = round(price * eur_per_usd * 100)
                else:
                    result.rejected.append((number, f"unknown currency {currency}"))
                    continue
        except ValueError:
            result.rejected.append((number, f"bad price {raw_price!r}"))
            continue
        if price_cents > 1_000_000:
            result.rejected.append((number, "price above 10.000"))
            continue
        raw_stock = (row.get("stock") or "0").strip()
        if raw_stock.isdigit():
            stock = int(raw_stock)
        else:
            if raw_stock.lower() in ("", "n/a", "-"):
                stock = 0
            else:
                result.rejected.append((number, f"bad stock {raw_stock!r}"))
                continue
        if stock > 100_000:
            result.rejected.append((number, "stock too large"))
            continue
        seen.add(sku)
        result.products.append(Product(sku, name, price_cents, stock))
    return result

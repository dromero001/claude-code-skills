from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Callable


class UnknownCoupon(Exception):
    pass


# Every kind the schema allows (see the CHECK on coupons.kind) has a rule here.
RULES: dict[str, Callable[[int, int], int]] = {
    "percent": lambda total, value: total * value // 100,
    "fixed": lambda total, value: value,
}


@dataclass(frozen=True)
class Applied:
    total_cents: int
    discount_cents: int
    label: str


def apply_coupon(db: sqlite3.Connection, total_cents: int, code: str) -> Applied:
    row = db.execute("select kind, value, label from coupons where code = ?", (code.strip().upper(),)).fetchone()
    if row is None:
        raise UnknownCoupon(code)
    kind, value, label = row
    discount = min(RULES[kind](total_cents, value), total_cents)
    return Applied(total_cents - discount, discount, label.strip() or code.strip().upper())

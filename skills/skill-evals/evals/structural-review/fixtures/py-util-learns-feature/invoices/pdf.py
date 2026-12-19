from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from common.text import slugify


@dataclass(frozen=True)
class Invoice:
    number: str
    customer_name: str
    issued: date


def pdf_path(folder: Path, invoice: Invoice) -> Path:
    return folder / f"{slugify(invoice.customer_name, for_invoice=True, year=invoice.issued.year)}.pdf"

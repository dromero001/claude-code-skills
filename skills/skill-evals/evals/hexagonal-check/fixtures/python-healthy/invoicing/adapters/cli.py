from __future__ import annotations

import argparse
from decimal import Decimal

from invoicing.application.issue_invoice import IssueInvoice
from invoicing.domain.invoice import InvoiceError, InvoiceLine


def run(issue: IssueInvoice, argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="invoice")
    parser.add_argument("customer")
    parser.add_argument("line", nargs="+", help="description:quantity:unit_price")
    args = parser.parse_args(argv)
    lines = []
    for raw in args.line:
        description, quantity, price = raw.rsplit(":", 2)
        lines.append(InvoiceLine(description, int(quantity), Decimal(price)))
    try:
        invoice = issue.issue(args.customer, lines)
    except InvoiceError as e:
        print(f"error: {e.__class__.__name__}: {e}")
        return 1
    print(f"{invoice.number} {invoice.total}")
    return 0

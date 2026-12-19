import sqlite3
import sys
from decimal import Decimal

from invoicing.adapters.cli import run
from invoicing.adapters.sqlite_invoices import SqliteInvoiceNumbers, SqliteInvoices
from invoicing.adapters.system_calendar import SystemCalendar
from invoicing.application.issue_invoice import IssueInvoice


def main() -> int:
    db = sqlite3.connect("invoices.db")
    issue = IssueInvoice(SqliteInvoices(db), SystemCalendar(), SqliteInvoiceNumbers(db), Decimal("0.21"))
    return run(issue, sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())

from __future__ import annotations

from datetime import date

from billing.invoices import Invoice


def _eur(cents: int) -> str:
    euros = cents // 100
    rest = cents % 100
    return f"{euros},{rest:02d} €"


def reminder_text(invoice: Invoice, today: date) -> str | None:
    """The reminder for an unpaid invoice past its due date, or None when no reminder is due."""
    if invoice.paid:
        return None
    days_late = (today - invoice.due_date).days
    if days_late <= 0:
        return None
    return (
        f"Invoice {invoice.number} for {_eur(invoice.total_cents)} was due on "
        f"{invoice.due_date.isoformat()} and is {days_late} days overdue."
    )

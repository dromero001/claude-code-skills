"""The invoice as the customer reads it."""
from billing.money import text


def render(invoice):
    rows = [f"Invoice {invoice.number} for {invoice.customer}"]
    rows += [f"{line.text}: {text(line.cents)}" for line in invoice.lines]
    if invoice.discount:
        rows.append(f"Discount: {text(-invoice.discount)}")
    rows.append(f"VAT: {text(invoice.tax)}")
    rows.append(f"Total: {text(invoice.total)}")
    return "\n".join(rows)

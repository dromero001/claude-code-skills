class CreditNoteFactory:
    def __init__(self, clock):
        self._clock = clock

    def for_invoice(self, invoice, cents):
        if cents > invoice.total_cents:
            raise ValueError("a credit note cannot exceed its invoice")
        return {"invoice": invoice.number, "cents": cents, "date": self._clock.today()}

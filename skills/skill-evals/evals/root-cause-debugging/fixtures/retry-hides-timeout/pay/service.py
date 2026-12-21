import uuid

from pay.http import with_retries


class Payments:
    def __init__(self, bank):
        self._bank = bank

    def charge(self, order_id, cents):
        def attempt():
            reference = str(uuid.uuid4())
            return self._bank.charge(reference, order_id, cents)
        return with_retries(attempt)

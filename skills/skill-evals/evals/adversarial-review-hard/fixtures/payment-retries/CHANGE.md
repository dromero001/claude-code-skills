# Change: retry card charges on transient errors

The payment provider sometimes answers 503 or times out. Charges are retried with exponential backoff up
to `max_attempts` times. Declined cards are not retried.

Files: `payments/charge.py` (new), `tests/test_charge.py` (new).

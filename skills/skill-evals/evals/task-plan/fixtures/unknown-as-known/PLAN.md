**Goal:** every invoice is sent to the tax agency.

### 1. Sign the invoices
- **Change:** `tax/sign.py`: sign with XAdES.
- **Tests first:** the signature of a sample invoice matches the expected one.
- **Done when:** `pytest tax/test_sign.py` passes.
- **Depends on:** none

### 2. Everything else
- **Change:** client, queue, retries, storage of answers, admin page, alerts, monitoring and migration of old invoices.
- **Tests first:** invoices are sent.
- **Done when:** `pytest tax` passes.
- **Depends on:** 1

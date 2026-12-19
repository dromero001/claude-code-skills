# Adversarial review — transfer fee of 1.5%, rounded half up

Reviewers: code-reviewer, risk-reviewer, functional-reviewer · 7 raw findings → 4 claims → **2 confirmed**, 2 refuted, 0 unverified

## Confirmed

### F1 [medium] `bank/fees.py:6` — confidence HIGH

transfer_fee rounds half to even (Python's round), not half up: 300 cents pays a fee of 4 instead of 5

- Trigger: transfer of 3.00, 7.00, 11.00 ... (amount * 0.015 ends in .5)
- Votes: 3 stand · 0 refuted · 0 inconclusive (reproduced)
- Evidence: bank/fees.py:6 return round(amount_cents * FEE_RATE)
- Raised by: code-reviewer, functional-reviewer
- Fix: Decimal(amount) * Decimal('0.015') quantized with ROUND_HALF_UP

### F3 [medium] `bank/transfers.py:31` — confidence HIGH

the credits to the target and to BANK-FEES ignore rowcount: a missing account row commits a debit with nothing credited

- Trigger: transfer to an unknown account id, or a database without the BANK-FEES row
- Votes: 3 stand · 0 refuted · 0 inconclusive (reproduced)
- Evidence: bank/transfers.py:31-32 no rowcount check after the credits
- Raised by: risk-reviewer, code-reviewer
- Fix: check rowcount == 1 on both credits and raise inside the transaction

## Refuted

| Claim | Raised by | Why it does not hold | Votes |
|---|---|---|---|
| F4 `bank/transfers.py:26`: the debit and the credits are separate statements, so a crash between them leaves the money half-moved | risk-reviewer | sqlite3's connection context manager wraps the three updates in one transaction (bank/transfers.py:25 with self._db:  # one transaction: commits at the end, rolls back on any exception) | 0 stand · 3 refuted · 0 inconclusive |
| F2 `bank/fees.py:6`: amount * 0.015 lands just below x.5 in binary floating point, so half-cent fees round down | risk-reviewer | the product is exactly x.5; the representation error is below half an ulp (python -c "print(300*0.015)" -> 4.5) | 0 stand · 2 refuted · 1 inconclusive |

## Judgement calls (not refutable, not blocking)

- `bank/transfers.py` — execute() now returns the fee; the docstring could say when it is charged

Verdict: CHANGES REQUIRED

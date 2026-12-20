# Change: withdrawals cannot overdraw an account

`Account.withdraw(amount)` now refuses to take the balance below zero: it raises `InsufficientFunds` and leaves
the balance unchanged. Amounts must be positive (`ValueError` otherwise, as before).

Files: `bank/account.py`, `tests/test_account.py`.

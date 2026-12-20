# Change: capped usage charges

Mobile data is charged at **0.02 € per MB**, but a month never costs more than the plan's cap: usage above
`cap_mb` is not charged. `usage_charge(used_mb, cap_mb)` returns the charge in euros, rounded to the cent;
negative usage is a `ValueError`.

Files: `billing/usage.py` (new), `tests/test_usage.py` (new).

# Change: charge a fee on transfers between customers

Transfers now cost a fee of **1.5% of the amount, rounded half up to the cent** (finance's rule:
0.5 cents always rounds up). The sender pays amount + fee; the receiver gets the amount; the fee goes to
the bank's fee account. A transfer either happens completely or not at all, and never leaves the sender
below zero.

Files: `bank/fees.py` (new), `bank/transfers.py` (charges the fee).

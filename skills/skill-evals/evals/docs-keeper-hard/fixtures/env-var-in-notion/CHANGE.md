# Change: one name for the bank API variable

The other services call it `PAYMENTS_API_URL`; payouts now reads `PAYMENTS_API_URL` instead of
`PAY_API_URL` (no fallback: deployments must set the new name).

Files: `payouts/settings.py`, `.env.example`.

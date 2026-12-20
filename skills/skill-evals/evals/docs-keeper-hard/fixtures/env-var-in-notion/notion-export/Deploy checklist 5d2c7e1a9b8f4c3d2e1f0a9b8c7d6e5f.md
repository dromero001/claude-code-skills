# Deploy checklist

Last edited time: 2026-12-02T08:00:00Z

1. Set the environment variables: `PAY_API_URL` (the bank's payout API) and `PAYOUT_HOUR` (0-23).
2. Run the migrations: `python -m payouts.migrate`.
3. Check the first night's log for `payouts sent`.

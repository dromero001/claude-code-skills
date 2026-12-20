import os

API_URL = os.environ["PAYMENTS_API_URL"]
HOUR = int(os.environ.get("PAYOUT_HOUR", "2"))

# Change: subscriptions and their billing

New package `billing`: customers subscribe to a plan by the month or by the year, and we charge them on their own.

This change brings the rules. The nightly job that calls them (retries, suspension, refunds, changes of plan) comes in the next one.

**Plans and prices**
- Three plans. A year costs ten months. An unknown plan or period is refused.
- Units used beyond the ones included are charged one by one. A negative use is refused.
- Upgrading in the middle of a period charges the difference for the days left, rounded down. A cheaper plan is not charged or refunded.
- A plan has a number of seats; one more than that is refused.

**Invoices**
- An invoice has the plan, the extra units if there are any, the discount and the VAT. The VAT is worked out after the discount.
- A coupon is valid until its last day, included. Some only work on the first invoice.
- VAT is the one of the customer's country (Spain 21 %, France 20 %, Germany 19 %, Portugal 23 %). A business of another country pays none, a Spanish one
  does. We do not sell to other countries: they are refused.
- The customer reads the invoice as text; the discount only appears if there is one.

**Payments**
- When the charge goes well the invoice is paid, the subscription is active and we publish `InvoicePaid`.
- When the bank declines it, the invoice is unpaid, the subscription is past due since that day and we publish `PaymentFailed` with the attempt number.
- When the gateway does not answer in time nobody knows whether the customer was charged: the invoice is left pending, the subscription does not
  change and nothing is published. The same goes for a renewal: the next try charges the same invoice.
- A failed payment is tried again 1, 3 and 5 days after the first failure. After the last one the subscription is suspended.

**Renewal, access and cancellation**
- A subscription renews on its day: the same day of the next month or year, or the last one of the month if there is no such day,
  always counted from the last renewal day (after 28 February it stays on the 28th). If we are late, the new
  period still starts when the last one ended.
- Past due, the customer can still use the product for 7 days: on day 7 they can, on day 8 they cannot.
- On cancelling, access lasts until the renewal day, not included, and we publish `SubscriptionCancelled` with that day, which support needs. Cancelling
  twice is refused.
- A year cancelled in its first 14 days, day 14 included, is refunded in full. A month is not refunded.

Files: `billing/` (17 files, new) and `tests/` (new).

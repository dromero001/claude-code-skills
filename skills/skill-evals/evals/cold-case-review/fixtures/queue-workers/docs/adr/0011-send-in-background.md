# ADR 11. Emails are sent in the background

Accepted, 2026-07-02.

`notify` leaves the email in a queue and returns. The mail server sometimes takes 20 seconds to answer, and meanwhile the customer was
looking at a frozen payment page and paying again.

Three workers empty the queue. An address that the server refuses is written to the log, so that support can call the customer.

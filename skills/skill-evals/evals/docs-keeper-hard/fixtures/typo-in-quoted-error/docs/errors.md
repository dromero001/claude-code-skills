# Errors

| Message | When | What to do |
|---|---|---|
| `Invalid ammount` | the amount is zero or negative | send a positive amount in cents |
| `Unknown order` | the order id does not exist | check the id |

Clients match on these messages, so they only change in a new major version.

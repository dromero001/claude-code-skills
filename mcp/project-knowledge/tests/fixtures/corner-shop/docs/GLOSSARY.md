# Glossary

The agreed words of the shop's domain. Use them in code, documentation and interface text.

## Sales

### Customer
**Means:** A person or company that has placed at least one order with the shop.
**Not:** A *visitor* browses without an account; a *courier* delivers but buys nothing.
**Avoid:** client (in our integrations that is the API consumer), buyer
**In the code:** `Customer` (sales module), table `customers`
**Decided:** 2026-09-01, kick-off with the shop owner

### Order
**Means:** A customer's confirmed request to buy the items of their basket, at the prices of that moment.
**Not:** A *basket* is not confirmed yet and its prices can still change.
**Avoid:** purchase, booking — a booking reserves a time slot, which the shop does not do
**In the code:** `Order`, table `orders`
**Decided:** 2026-09-01, kick-off with the shop owner

### Purchase order
**Means:** What the shop sends to a supplier to restock its shelves.
**Not:** A customer's *order*.
**Avoid:** supplier order
**In the code:** `PurchaseOrder` (inventory module)
**Decided:** 2026-09-15, issue #12

## Delivery

### Shipment
**Means:** The parcels that carry one order, or part of it, from the shop to the customer with one courier and one
tracking number.
**Not:** An *order* can be split into several shipments.
**Avoid:** delivery (that is the moment the shipment is handed over), parcel
**In the code:** `Shipment`, table `shipments`
**Decided:** 2026-09-01, kick-off with the shop owner

## Payments

### Refund
**Means:** Money returned to a customer for an order, in full or in part, always with a reason.
**Not:** A *cancellation* stops an order before the payment is captured, so nothing is refunded.
**Avoid:** chargeback (the bank starts it, not us), reimbursement
**In the code:** `Refund`, table `refunds`
**Decided:** 2026-10-02, release 1.1.0

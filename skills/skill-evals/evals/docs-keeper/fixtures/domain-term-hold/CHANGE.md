# Change: hold stock during checkout

Customers were charged and then refunded when someone else bought the last unit while they were paying.
Now, when checkout starts, the units of every line are held for that customer for 15 minutes (a
`StockHold`); paying turns the holds into the order, and holds that expire give the units back.

Files: `src/main/kotlin/shop/domain/StockHold.kt` (new), `src/main/kotlin/shop/domain/Stock.kt`,
`src/main/kotlin/shop/application/Checkout.kt`.

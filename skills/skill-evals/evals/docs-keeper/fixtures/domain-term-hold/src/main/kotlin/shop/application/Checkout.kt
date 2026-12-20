package shop.application

import java.time.Clock
import shop.domain.Stock
import shop.domain.StockHold

class Checkout(private val stock: (String) -> Stock, private val clock: Clock) {
    fun start(lines: Map<String, Int>): List<StockHold> =
        lines.map { (sku, units) -> stock(sku).hold(units, clock.instant()) }

    fun expire(holds: List<StockHold>) {
        holds.filter { it.isExpired(clock.instant()) }.forEach { stock(it.sku).release(it) }
    }
}

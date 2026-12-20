package shop.domain

import java.time.Instant

class Stock(val sku: String, var available: Int) {
    fun hold(units: Int, now: Instant): StockHold {
        require(units <= available) { "only $available left of $sku" }
        available -= units
        return StockHold(sku, units, now.plus(StockHold.DURATION))
    }

    fun release(hold: StockHold) {
        available += hold.units
    }
}

package shop.domain

import java.time.Duration
import java.time.Instant

/** Units of a product kept aside for one checkout until it is paid or the hold expires. */
class StockHold(val sku: String, val units: Int, val expiresAt: Instant) {
    fun isExpired(now: Instant) = now.isAfter(expiresAt)

    companion object {
        val DURATION: Duration = Duration.ofMinutes(15)
    }
}

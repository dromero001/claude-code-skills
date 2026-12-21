package bank

import java.io.IOException
import java.util.logging.Logger

class HttpRates(private val get: (String) -> String) : Rates {
    private val log = Logger.getLogger(HttpRates::class.java.name)

    override fun rate(currency: String): Double =
        try {
            get("/rates/$currency").toDouble()
        } catch (e: IOException) {
            log.warning("rates API failed for $currency: ${e.message}")
            throw RatesUnavailable(currency, e)
        }
}

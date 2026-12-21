package bank

interface Rates {
    /** @throws RatesUnavailable when the source cannot answer */
    fun rate(currency: String): Double
}

class RatesUnavailable(currency: String, cause: Throwable) : RuntimeException("no rate for $currency", cause)

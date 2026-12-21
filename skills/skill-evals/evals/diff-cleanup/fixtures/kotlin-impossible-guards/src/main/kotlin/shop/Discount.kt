package shop

data class Customer(val name: String, val member: Boolean)

class Discount(private val prices: Prices, private val percent: Int) {
    init {
        require(percent in 0..100) { "percent must be between 0 and 100: $percent" }
    }

    fun priceFor(customer: Customer, sku: String): Long {
        if (customer == null) {
            return 0
        }
        try {
            val price = prices.of(sku)
            return if (customer.member) price - price * percent / 100 else price
        } catch (e: Exception) {
            println("error: $e")
            throw e
        }
    }
}

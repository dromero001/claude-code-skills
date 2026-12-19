package com.acme.shop.application

import com.acme.shop.application.port.Carts
import com.acme.shop.application.port.Customers
import com.acme.shop.domain.Cart
import com.acme.shop.domain.Customer
import com.acme.shop.domain.Money
import com.acme.shop.domain.PricingPolicy

data class CheckoutPreview(val cart: Cart, val customer: Customer, val total: Money)

class PreviewCheckout(
    private val carts: Carts,
    private val customers: Customers,
    private val pricing: PricingPolicy,
) {
    operator fun invoke(customerId: String): CheckoutPreview {
        val cart = carts.forCustomer(customerId)
        val customer = customers.byId(customerId)
        return CheckoutPreview(cart, customer, pricing.total(cart, customer))
    }
}

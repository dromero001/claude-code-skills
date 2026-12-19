package com.acme.shop.domain

/** Every price rule of the shop lives here, so checkout, invoices and the preview agree. */
class PricingPolicy {
    fun total(cart: Cart, customer: Customer): Money {
        val subtotal = cart.subtotal
        val loyalty = if (customer.loyaltyMember) subtotal.percent(5) else Money.ZERO
        return subtotal - loyalty
    }
}

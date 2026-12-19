package com.acme.shop.domain

data class CartLine(val sku: String, val unitPrice: Money, val quantity: Int) {
    init { require(quantity > 0) { "quantity must be positive" } }
    val subtotal: Money get() = unitPrice * quantity
}

data class Cart(val customerId: String, val lines: List<CartLine>) {
    val subtotal: Money get() = lines.fold(Money.ZERO) { acc, line -> acc + line.subtotal }
}

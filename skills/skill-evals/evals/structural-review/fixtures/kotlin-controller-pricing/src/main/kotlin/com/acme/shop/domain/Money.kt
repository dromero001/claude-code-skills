package com.acme.shop.domain

@JvmInline
value class Money(val cents: Long) {
    operator fun plus(other: Money) = Money(cents + other.cents)
    operator fun minus(other: Money) = Money(cents - other.cents)
    operator fun times(quantity: Int) = Money(cents * quantity)
    fun percent(p: Int) = Money(cents * p / 100)

    companion object {
        val ZERO = Money(0)
    }
}

package com.acme.bank.domain

import java.math.BigDecimal

data class Money(val amount: BigDecimal) {
    init { require(amount.scale() <= 2) { "money has at most two decimals" } }
    operator fun plus(other: Money) = Money(amount + other.amount)
    operator fun minus(other: Money) = Money(amount - other.amount)
    fun isNegative() = amount.signum() < 0
}

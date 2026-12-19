package com.acme.bank.domain

@JvmInline value class AccountId(val value: String)

class InsufficientFunds(val account: AccountId) : RuntimeException("insufficient funds in ${account.value}")

data class Account(val id: AccountId, val balance: Money, val overdraftLimit: Money) {
    fun withdraw(amount: Money): Account {
        val after = balance - amount
        if ((after + overdraftLimit).isNegative()) throw InsufficientFunds(id)
        return copy(balance = after)
    }

    fun deposit(amount: Money): Account = copy(balance = balance + amount)
}

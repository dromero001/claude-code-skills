package com.acme.bank.application

import com.acme.bank.adapter.persistence.PostgresAccountRepository
import com.acme.bank.domain.AccountId
import com.acme.bank.domain.Money

class TransferMoney(private val accounts: PostgresAccountRepository) {

    fun transfer(from: AccountId, to: AccountId, amount: Money) {
        val source = accounts.load(from).withdraw(amount)
        val target = accounts.load(to).deposit(amount)
        accounts.save(source)
        accounts.save(target)
    }
}

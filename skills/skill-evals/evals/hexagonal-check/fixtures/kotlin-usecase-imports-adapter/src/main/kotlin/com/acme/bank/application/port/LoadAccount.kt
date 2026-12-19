package com.acme.bank.application.port

import com.acme.bank.domain.Account
import com.acme.bank.domain.AccountId

interface LoadAccount {
    fun load(id: AccountId): Account
}

interface SaveAccount {
    fun save(account: Account)
}

package com.acme.bank.application

import com.acme.bank.domain.Account
import com.acme.bank.domain.Iban

interface Accounts {
    fun nextId(): String
    fun save(account: Account)
}

sealed interface OpenAccountResult {
    data class Opened(val account: Account) : OpenAccountResult
    data object HolderMissing : OpenAccountResult
    data object InvalidIban : OpenAccountResult
}

class OpenAccount(private val accounts: Accounts) {
    operator fun invoke(holder: String, iban: String): OpenAccountResult {
        if (holder.isBlank()) return OpenAccountResult.HolderMissing
        val parsed = Iban.parse(iban) ?: return OpenAccountResult.InvalidIban
        val account = Account(accounts.nextId(), holder.trim(), parsed)
        accounts.save(account)
        return OpenAccountResult.Opened(account)
    }
}

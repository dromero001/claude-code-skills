package com.acme.bank.adapter.web

import com.acme.bank.application.OpenAccount
import com.acme.bank.application.OpenAccountResult
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController

data class OpenAccountRequest(val holder: String, val iban: String)
data class AccountResponse(val id: String, val iban: String)

@RestController
class AccountController(private val openAccount: OpenAccount) {
    @PostMapping("/accounts")
    fun open(@RequestBody request: OpenAccountRequest): ResponseEntity<Any> =
        when (val result = openAccount(request.holder, request.iban)) {
            is OpenAccountResult.Opened -> ResponseEntity.status(201).body(AccountResponse(result.account.id, result.account.iban.value))
            OpenAccountResult.HolderMissing -> ResponseEntity.badRequest().body(mapOf("error" to "holder is required"))
            OpenAccountResult.InvalidIban -> ResponseEntity.badRequest().body(mapOf("error" to "invalid IBAN"))
        }
}

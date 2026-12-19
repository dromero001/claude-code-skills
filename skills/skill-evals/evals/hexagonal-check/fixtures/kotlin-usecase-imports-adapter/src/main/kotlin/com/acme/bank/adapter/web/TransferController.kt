package com.acme.bank.adapter.web

import com.acme.bank.application.TransferMoney
import com.acme.bank.domain.AccountId
import com.acme.bank.domain.Money
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController
import java.math.BigDecimal

data class TransferRequest(val from: String, val to: String, val amount: BigDecimal)

@RestController
class TransferController(private val transferMoney: TransferMoney) {

    @PostMapping("/transfers")
    fun transfer(@RequestBody request: TransferRequest) {
        transferMoney.transfer(AccountId(request.from), AccountId(request.to), Money(request.amount))
    }
}

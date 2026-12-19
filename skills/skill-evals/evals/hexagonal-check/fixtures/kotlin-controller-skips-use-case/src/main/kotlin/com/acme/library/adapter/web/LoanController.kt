package com.acme.library.adapter.web

import com.acme.library.adapter.persistence.JdbcLoanRepository
import com.acme.library.application.BorrowBook
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController
import java.math.BigDecimal
import java.time.LocalDate
import java.time.temporal.ChronoUnit

data class BorrowRequest(val memberId: String, val isbn: String)
data class FeesResponse(val memberId: String, val total: BigDecimal)

@RestController
class LoanController(private val borrowBook: BorrowBook, private val loans: JdbcLoanRepository) {

    @PostMapping("/loans")
    fun borrow(@RequestBody request: BorrowRequest) = borrowBook.borrow(request.memberId, request.isbn, LocalDate.now())

    @GetMapping("/members/{memberId}/fees")
    fun fees(@PathVariable memberId: String): FeesResponse {
        val today = LocalDate.now()
        val total = loans.activeLoansOf(memberId)
            .filter { it.isOverdue(today) }
            .map { BigDecimal("0.25").multiply(BigDecimal(ChronoUnit.DAYS.between(it.dueOn, today))) }
            .fold(BigDecimal.ZERO, BigDecimal::add)
            .min(BigDecimal("10.00"))
        return FeesResponse(memberId, total)
    }
}

package com.acme.library.domain

import java.time.LocalDate

data class Loan(val memberId: String, val isbn: String, val borrowedOn: LocalDate, val dueOn: LocalDate) {
    fun isOverdue(today: LocalDate) = today.isAfter(dueOn)
}

class LoanLimitReached(memberId: String) : RuntimeException("member $memberId already has 3 loans")

object LoanPolicy {
    const val MAX_ACTIVE_LOANS = 3
    const val LOAN_DAYS = 21L

    fun open(memberId: String, isbn: String, activeLoans: Int, today: LocalDate): Loan {
        if (activeLoans >= MAX_ACTIVE_LOANS) throw LoanLimitReached(memberId)
        return Loan(memberId, isbn, today, today.plusDays(LOAN_DAYS))
    }
}

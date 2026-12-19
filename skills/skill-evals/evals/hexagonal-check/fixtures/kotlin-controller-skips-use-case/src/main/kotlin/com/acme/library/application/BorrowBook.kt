package com.acme.library.application

import com.acme.library.application.port.LoanRepository
import com.acme.library.domain.Loan
import com.acme.library.domain.LoanPolicy
import java.time.LocalDate

class BorrowBook(private val loans: LoanRepository) {

    fun borrow(memberId: String, isbn: String, today: LocalDate): Loan {
        val loan = LoanPolicy.open(memberId, isbn, loans.activeLoansOf(memberId).size, today)
        loans.add(loan)
        return loan
    }
}

package com.acme.library.application.port

import com.acme.library.domain.Loan

interface LoanRepository {
    fun activeLoansOf(memberId: String): List<Loan>
    fun add(loan: Loan)
}

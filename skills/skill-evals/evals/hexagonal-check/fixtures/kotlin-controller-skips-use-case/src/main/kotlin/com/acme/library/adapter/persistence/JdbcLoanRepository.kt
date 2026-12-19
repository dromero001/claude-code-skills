package com.acme.library.adapter.persistence

import com.acme.library.application.port.LoanRepository
import com.acme.library.domain.Loan
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.stereotype.Repository

@Repository
class JdbcLoanRepository(private val jdbc: JdbcTemplate) : LoanRepository {

    override fun activeLoansOf(memberId: String): List<Loan> =
        jdbc.query(
            "select member_id, isbn, borrowed_on, due_on from loans where member_id = ? and returned_on is null",
            { rs, _ -> Loan(rs.getString(1), rs.getString(2), rs.getDate(3).toLocalDate(), rs.getDate(4).toLocalDate()) },
            memberId,
        )

    override fun add(loan: Loan) {
        jdbc.update(
            "insert into loans (member_id, isbn, borrowed_on, due_on) values (?, ?, ?, ?)",
            loan.memberId, loan.isbn, loan.borrowedOn, loan.dueOn,
        )
    }
}

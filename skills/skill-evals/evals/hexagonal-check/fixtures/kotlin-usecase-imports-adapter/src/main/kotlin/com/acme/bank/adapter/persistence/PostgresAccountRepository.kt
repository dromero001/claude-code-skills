package com.acme.bank.adapter.persistence

import com.acme.bank.application.port.LoadAccount
import com.acme.bank.application.port.SaveAccount
import com.acme.bank.domain.Account
import com.acme.bank.domain.AccountId
import com.acme.bank.domain.Money
import java.sql.Connection
import javax.sql.DataSource

class PostgresAccountRepository(private val dataSource: DataSource) : LoadAccount, SaveAccount {

    override fun load(id: AccountId): Account = dataSource.connection.use { c: Connection ->
        c.prepareStatement("select balance, overdraft from accounts where id = ?").use { st ->
            st.setString(1, id.value)
            st.executeQuery().use { rs ->
                check(rs.next()) { "no account ${id.value}" }
                Account(id, Money(rs.getBigDecimal(1)), Money(rs.getBigDecimal(2)))
            }
        }
    }

    override fun save(account: Account) {
        dataSource.connection.use { c ->
            c.prepareStatement("update accounts set balance = ? where id = ?").use { st ->
                st.setBigDecimal(1, account.balance.amount)
                st.setString(2, account.id.value)
                st.executeUpdate()
            }
        }
    }
}

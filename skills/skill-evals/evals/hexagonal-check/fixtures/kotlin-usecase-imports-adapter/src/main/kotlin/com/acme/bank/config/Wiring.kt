package com.acme.bank.config

import com.acme.bank.adapter.persistence.PostgresAccountRepository
import com.acme.bank.application.TransferMoney
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import javax.sql.DataSource

@Configuration
class Wiring {
    @Bean fun accounts(dataSource: DataSource) = PostgresAccountRepository(dataSource)
    @Bean fun transferMoney(accounts: PostgresAccountRepository) = TransferMoney(accounts)
}

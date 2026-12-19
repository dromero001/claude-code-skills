package com.acme.shipping

import com.acme.shipping.adapter.persistence.JdbcShipmentRepository
import com.acme.shipping.application.DispatchShipment
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Bean
import org.springframework.jdbc.core.JdbcTemplate
import java.time.Clock

@SpringBootApplication
class ShippingApplication {
    @Bean fun clock(): Clock = Clock.systemUTC()
    @Bean fun shipments(jdbc: JdbcTemplate) = JdbcShipmentRepository(jdbc)
    @Bean fun dispatchShipment(shipments: JdbcShipmentRepository, clock: Clock) = DispatchShipment(shipments, clock)
}

fun main(args: Array<String>) {
    runApplication<ShippingApplication>(*args)
}

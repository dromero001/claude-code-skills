package com.acme.shipping.adapter.persistence

import com.acme.shipping.application.port.ShipmentRepository
import com.acme.shipping.domain.Shipment
import com.acme.shipping.domain.ShipmentStatus
import org.springframework.jdbc.core.JdbcTemplate
import java.sql.Timestamp

class JdbcShipmentRepository(private val jdbc: JdbcTemplate) : ShipmentRepository {

    override fun find(id: String): Shipment? =
        jdbc.query("select id, status, dispatched_at from shipments where id = ?", { rs, _ ->
            Shipment(rs.getString(1), ShipmentStatus.valueOf(rs.getString(2)), rs.getTimestamp(3)?.toInstant())
        }, id).firstOrNull()

    override fun save(shipment: Shipment) {
        jdbc.update(
            "update shipments set status = ?, dispatched_at = ? where id = ?",
            shipment.status.name, shipment.dispatchedAt?.let(Timestamp::from), shipment.id,
        )
    }
}

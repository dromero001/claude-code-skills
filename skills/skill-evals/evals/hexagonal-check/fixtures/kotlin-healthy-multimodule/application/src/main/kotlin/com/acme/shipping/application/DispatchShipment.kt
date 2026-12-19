package com.acme.shipping.application

import com.acme.shipping.application.port.ShipmentRepository
import com.acme.shipping.domain.Shipment
import java.time.Clock

class UnknownShipment(id: String) : RuntimeException("unknown shipment $id")

class DispatchShipment(private val shipments: ShipmentRepository, private val clock: Clock) {

    fun dispatch(id: String): Shipment {
        val shipment = shipments.find(id) ?: throw UnknownShipment(id)
        return shipment.dispatch(clock.instant()).also(shipments::save)
    }
}

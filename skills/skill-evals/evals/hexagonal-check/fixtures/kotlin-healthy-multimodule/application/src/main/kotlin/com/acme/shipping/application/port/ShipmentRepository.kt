package com.acme.shipping.application.port

import com.acme.shipping.domain.Shipment

interface ShipmentRepository {
    fun find(id: String): Shipment?
    fun save(shipment: Shipment)
}

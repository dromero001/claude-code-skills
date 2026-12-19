package com.acme.shipping.domain

import java.time.Instant

enum class ShipmentStatus { PACKED, DISPATCHED, DELIVERED }

class InvalidTransition(id: String, from: ShipmentStatus, to: ShipmentStatus) :
    RuntimeException("shipment $id cannot go from $from to $to")

data class Shipment(val id: String, val status: ShipmentStatus, val dispatchedAt: Instant? = null) {

    fun dispatch(at: Instant): Shipment {
        if (status != ShipmentStatus.PACKED) throw InvalidTransition(id, status, ShipmentStatus.DISPATCHED)
        return copy(status = ShipmentStatus.DISPATCHED, dispatchedAt = at)
    }
}

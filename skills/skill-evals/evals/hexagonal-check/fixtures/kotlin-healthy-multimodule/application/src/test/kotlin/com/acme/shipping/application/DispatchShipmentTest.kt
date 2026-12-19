package com.acme.shipping.application

import com.acme.shipping.application.port.ShipmentRepository
import com.acme.shipping.domain.Shipment
import com.acme.shipping.domain.ShipmentStatus
import java.time.Clock
import java.time.Instant
import java.time.ZoneOffset
import kotlin.test.Test
import kotlin.test.assertEquals

class DispatchShipmentTest {
    private val now = Instant.parse("2026-05-04T10:15:30Z")
    private val store = object : ShipmentRepository {
        val data = mutableMapOf("S1" to Shipment("S1", ShipmentStatus.PACKED))
        override fun find(id: String) = data[id]
        override fun save(shipment: Shipment) { data[shipment.id] = shipment }
    }

    @Test
    fun `dispatching a packed shipment records the time it left`() {
        val dispatched = DispatchShipment(store, Clock.fixed(now, ZoneOffset.UTC)).dispatch("S1")
        assertEquals(ShipmentStatus.DISPATCHED, dispatched.status)
        assertEquals(now, store.data["S1"]?.dispatchedAt)
    }
}

package com.acme.shipping.adapter.web

import com.acme.shipping.application.DispatchShipment
import com.acme.shipping.application.UnknownShipment
import com.acme.shipping.domain.InvalidTransition
import org.springframework.http.HttpStatus
import org.springframework.web.bind.annotation.ExceptionHandler
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController

data class ShipmentView(val id: String, val status: String, val dispatchedAt: String?)

@RestController
class ShipmentController(private val dispatchShipment: DispatchShipment) {

    @PostMapping("/shipments/{id}/dispatch")
    fun dispatch(@PathVariable id: String): ShipmentView =
        dispatchShipment.dispatch(id).let { ShipmentView(it.id, it.status.name, it.dispatchedAt?.toString()) }

    @ExceptionHandler(UnknownShipment::class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    fun unknown() = Unit

    @ExceptionHandler(InvalidTransition::class)
    @ResponseStatus(HttpStatus.CONFLICT)
    fun conflict() = Unit
}

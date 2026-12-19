package com.acme.shop.adapter.web

import com.acme.shop.application.PreviewCheckout
import com.acme.shop.domain.Money
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.RestController

data class PreviewResponse(val lines: Int, val subtotalCents: Long, val totalCents: Long)

@RestController
class CheckoutController(private val preview: PreviewCheckout) {
    @GetMapping("/customers/{id}/checkout-preview")
    fun preview(@PathVariable id: String): PreviewResponse {
        val p = preview(id)
        var total = p.total
        if (p.customer.completedOrders == 0) {
            var subtotal = Money.ZERO
            for (line in p.cart.lines) {
                subtotal += line.unitPrice * line.quantity
            }
            if (subtotal.cents > 10_000) {
                total -= subtotal.percent(10)
            }
        }
        return PreviewResponse(p.cart.lines.size, p.cart.subtotal.cents, total.cents)
    }
}

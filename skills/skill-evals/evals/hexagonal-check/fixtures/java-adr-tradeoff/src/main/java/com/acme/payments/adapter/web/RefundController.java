package com.acme.payments.adapter.web;

import com.acme.payments.application.RefundPayment;
import java.math.BigDecimal;
import java.util.UUID;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class RefundController {

    record RefundRequest(BigDecimal amount) {
    }

    private final RefundPayment refundPayment;

    RefundController(RefundPayment refundPayment) {
        this.refundPayment = refundPayment;
    }

    @PostMapping("/payments/{id}/refunds")
    void refund(@PathVariable UUID id, @RequestBody RefundRequest request) {
        refundPayment.refund(id, request.amount());
    }
}

package com.acme.payments.application;

import com.acme.payments.application.port.PaymentRepository;
import com.acme.payments.domain.Payment;
import com.acme.payments.domain.RefundPolicy;
import java.math.BigDecimal;
import java.time.Clock;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

@Service
public class RefundPayment {

    private final PaymentRepository payments;
    private final RestTemplate http;
    private final Clock clock;

    public RefundPayment(PaymentRepository payments, RestTemplate http, Clock clock) {
        this.payments = payments;
        this.http = http;
        this.clock = clock;
    }

    @Transactional
    public Payment refund(UUID paymentId, BigDecimal value) {
        Payment payment = payments.find(paymentId).orElseThrow();
        if (!RefundPolicy.withinWindow(payment, clock.instant())) {
            throw new RefundWindowClosed(paymentId);
        }
        Map<?, ?> verdict = http.postForObject("https://fraud.internal/v1/checks",
                Map.of("customer", payment.customerId(), "amount", value), Map.class);
        if (verdict != null && Boolean.TRUE.equals(verdict.get("block"))) {
            throw new RefundBlocked(paymentId);
        }
        Payment refunded = payment.refund(value);
        payments.save(refunded);
        return refunded;
    }

    public static class RefundWindowClosed extends RuntimeException {
        public RefundWindowClosed(UUID id) {
            super("refund window closed for " + id);
        }
    }

    public static class RefundBlocked extends RuntimeException {
        public RefundBlocked(UUID id) {
            super("refund blocked by fraud check for " + id);
        }
    }
}

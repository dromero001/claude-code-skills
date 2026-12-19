package com.acme.payments.domain;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record Payment(UUID id, String customerId, BigDecimal amount, Instant capturedAt, BigDecimal refunded) {

    public Payment refund(BigDecimal value) {
        BigDecimal total = refunded.add(value);
        if (value.signum() <= 0 || total.compareTo(amount) > 0) {
            throw new InvalidRefund(id, value);
        }
        return new Payment(id, customerId, amount, capturedAt, total);
    }

    public static class InvalidRefund extends RuntimeException {
        public InvalidRefund(UUID id, BigDecimal value) {
            super("cannot refund " + value + " of payment " + id);
        }
    }
}

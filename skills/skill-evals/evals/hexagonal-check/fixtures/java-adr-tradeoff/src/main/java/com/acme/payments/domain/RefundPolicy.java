package com.acme.payments.domain;

import java.time.Duration;
import java.time.Instant;

public final class RefundPolicy {

    private static final Duration WINDOW = Duration.ofDays(60);

    private RefundPolicy() {
    }

    public static boolean withinWindow(Payment payment, Instant now) {
        return !now.isAfter(payment.capturedAt().plus(WINDOW));
    }
}

package com.acme.payments.application.port;

import com.acme.payments.domain.Payment;
import java.util.Optional;
import java.util.UUID;

public interface PaymentRepository {
    Optional<Payment> find(UUID id);

    void save(Payment payment);
}

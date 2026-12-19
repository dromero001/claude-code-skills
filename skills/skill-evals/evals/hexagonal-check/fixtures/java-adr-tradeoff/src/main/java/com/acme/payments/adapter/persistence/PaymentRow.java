package com.acme.payments.adapter.persistence;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "payments")
class PaymentRow {
    @Id UUID id;
    String customerId;
    BigDecimal amount;
    Instant capturedAt;
    BigDecimal refunded;
}

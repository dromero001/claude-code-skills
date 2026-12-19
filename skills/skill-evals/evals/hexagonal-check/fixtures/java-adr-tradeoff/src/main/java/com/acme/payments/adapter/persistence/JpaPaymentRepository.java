package com.acme.payments.adapter.persistence;

import com.acme.payments.application.port.PaymentRepository;
import com.acme.payments.domain.Payment;
import jakarta.persistence.EntityManager;
import java.util.Optional;
import java.util.UUID;
import org.springframework.stereotype.Repository;

@Repository
class JpaPaymentRepository implements PaymentRepository {

    private final EntityManager em;

    JpaPaymentRepository(EntityManager em) {
        this.em = em;
    }

    @Override
    public Optional<Payment> find(UUID id) {
        return Optional.ofNullable(em.find(PaymentRow.class, id)).map(JpaPaymentRepository::toDomain);
    }

    @Override
    public void save(Payment p) {
        PaymentRow row = new PaymentRow();
        row.id = p.id();
        row.customerId = p.customerId();
        row.amount = p.amount();
        row.capturedAt = p.capturedAt();
        row.refunded = p.refunded();
        em.merge(row);
    }

    private static Payment toDomain(PaymentRow r) {
        return new Payment(r.id, r.customerId, r.amount, r.capturedAt, r.refunded);
    }
}

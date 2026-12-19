package com.shop.orders.domain;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "orders")
public class Order {

    @Id
    private UUID id;

    @OneToMany(cascade = CascadeType.ALL)
    private List<OrderLine> lines = new ArrayList<>();

    private boolean placed;

    protected Order() {
    }

    public Order(UUID id) {
        this.id = id;
    }

    public void addLine(OrderLine line) {
        if (placed) {
            throw new IllegalStateException("a placed order cannot change");
        }
        lines.add(line);
    }

    public void place() {
        if (lines.isEmpty()) {
            throw new IllegalStateException("an order needs at least one line");
        }
        placed = true;
    }

    public UUID id() {
        return id;
    }

    public long totalCents() {
        return lines.stream().mapToLong(OrderLine::subtotalCents).sum();
    }
}

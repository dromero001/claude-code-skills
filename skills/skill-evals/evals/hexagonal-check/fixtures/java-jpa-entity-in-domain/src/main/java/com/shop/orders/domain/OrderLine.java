package com.shop.orders.domain;

public record OrderLine(String sku, int quantity, long unitPriceCents) {

    public OrderLine {
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantity must be positive");
        }
    }

    public long subtotalCents() {
        return quantity * unitPriceCents;
    }
}

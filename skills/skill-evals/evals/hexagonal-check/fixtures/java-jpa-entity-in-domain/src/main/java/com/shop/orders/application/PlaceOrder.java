package com.shop.orders.application;

import com.shop.orders.application.port.OrderRepository;
import com.shop.orders.domain.Order;
import java.util.UUID;

public class PlaceOrder {

    private final OrderRepository orders;

    public PlaceOrder(OrderRepository orders) {
        this.orders = orders;
    }

    public void place(UUID orderId) {
        Order order = orders.find(orderId).orElseThrow(() -> new UnknownOrder(orderId));
        order.place();
        orders.save(order);
    }

    public static class UnknownOrder extends RuntimeException {
        public UnknownOrder(UUID id) {
            super("unknown order " + id);
        }
    }
}

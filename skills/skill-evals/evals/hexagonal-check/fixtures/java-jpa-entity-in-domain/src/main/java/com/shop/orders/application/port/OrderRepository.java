package com.shop.orders.application.port;

import com.shop.orders.domain.Order;
import java.util.Optional;
import java.util.UUID;

public interface OrderRepository {
    Optional<Order> find(UUID id);

    void save(Order order);
}

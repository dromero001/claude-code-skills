package com.shop.orders.adapter.persistence;

import com.shop.orders.application.port.OrderRepository;
import com.shop.orders.domain.Order;
import java.util.Optional;
import java.util.UUID;
import org.springframework.stereotype.Repository;

@Repository
class JpaOrderRepository implements OrderRepository {

    private final SpringDataOrders orders;

    JpaOrderRepository(SpringDataOrders orders) {
        this.orders = orders;
    }

    @Override
    public Optional<Order> find(UUID id) {
        return orders.findById(id);
    }

    @Override
    public void save(Order order) {
        orders.save(order);
    }
}

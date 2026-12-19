package com.shop.orders.adapter.persistence;

import com.shop.orders.domain.Order;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

interface SpringDataOrders extends JpaRepository<Order, UUID> {
}

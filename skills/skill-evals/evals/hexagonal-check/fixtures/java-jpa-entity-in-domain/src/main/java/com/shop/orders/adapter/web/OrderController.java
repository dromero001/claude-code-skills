package com.shop.orders.adapter.web;

import com.shop.orders.application.PlaceOrder;
import java.util.UUID;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
class OrderController {

    private final PlaceOrder placeOrder;

    OrderController(PlaceOrder placeOrder) {
        this.placeOrder = placeOrder;
    }

    @PostMapping("/orders/{id}/place")
    ResponseEntity<Void> place(@PathVariable UUID id) {
        placeOrder.place(id);
        return ResponseEntity.accepted().build();
    }
}

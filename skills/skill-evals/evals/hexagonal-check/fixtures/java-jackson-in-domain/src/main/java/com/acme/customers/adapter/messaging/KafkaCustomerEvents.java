package com.acme.customers.adapter.messaging;

import com.acme.customers.application.port.CustomerEvents;
import com.acme.customers.domain.Customer;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import org.springframework.kafka.core.KafkaTemplate;

class KafkaCustomerEvents implements CustomerEvents {

    private final KafkaTemplate<String, String> kafka;
    private final ObjectMapper json;

    KafkaCustomerEvents(KafkaTemplate<String, String> kafka, ObjectMapper json) {
        this.kafka = kafka;
        this.json = json;
    }

    @Override
    public void registered(Customer customer) {
        try {
            String payload = json.writeValueAsString(Map.of(
                    "type", "customer-registered",
                    "id", customer.getId().toString(),
                    "email", customer.getEmail().value()));
            kafka.send("customers", customer.getId().toString(), payload);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("cannot serialise event", e);
        }
    }
}

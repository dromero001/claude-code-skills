package com.acme.customers.application.port;

import com.acme.customers.domain.Customer;

public interface CustomerEvents {
    void registered(Customer customer);
}

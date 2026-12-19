package com.acme.customers.application.port;

import com.acme.customers.domain.Customer;
import com.acme.customers.domain.Email;

public interface CustomerRepository {
    boolean exists(Email email);

    void add(Customer customer);
}

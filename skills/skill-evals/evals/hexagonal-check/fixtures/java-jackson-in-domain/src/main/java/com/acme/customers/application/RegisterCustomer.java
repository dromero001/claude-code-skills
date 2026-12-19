package com.acme.customers.application;

import com.acme.customers.application.port.CustomerEvents;
import com.acme.customers.application.port.CustomerRepository;
import com.acme.customers.application.port.PasswordHasher;
import com.acme.customers.domain.Customer;
import com.acme.customers.domain.Email;
import java.util.UUID;
import java.util.function.Supplier;

public class RegisterCustomer {

    private final CustomerRepository customers;
    private final PasswordHasher hasher;
    private final CustomerEvents events;
    private final Supplier<UUID> ids;

    public RegisterCustomer(CustomerRepository customers, PasswordHasher hasher, CustomerEvents events,
            Supplier<UUID> ids) {
        this.customers = customers;
        this.hasher = hasher;
        this.events = events;
        this.ids = ids;
    }

    public Customer register(String email, String rawPassword) {
        Email address = new Email(email);
        if (customers.exists(address)) {
            throw new EmailTaken(address);
        }
        Customer customer = new Customer(ids.get(), address, hasher.hash(rawPassword));
        customers.add(customer);
        events.registered(customer);
        return customer;
    }

    public static class EmailTaken extends RuntimeException {
        public EmailTaken(Email email) {
            super("email already registered: " + email.value());
        }
    }
}

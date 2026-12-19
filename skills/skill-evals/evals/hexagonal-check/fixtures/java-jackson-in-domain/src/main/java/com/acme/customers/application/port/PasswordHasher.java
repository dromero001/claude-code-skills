package com.acme.customers.application.port;

public interface PasswordHasher {
    String hash(String rawPassword);
}

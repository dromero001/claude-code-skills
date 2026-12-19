package com.acme.customers.domain;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.UUID;

public class Customer {

    @JsonProperty("customer_id")
    private final UUID id;

    @JsonProperty("email")
    private final Email email;

    @JsonIgnore
    private final String passwordHash;

    private boolean verified;

    public Customer(UUID id, Email email, String passwordHash) {
        this.id = id;
        this.email = email;
        this.passwordHash = passwordHash;
    }

    public void verify() {
        if (verified) {
            throw new IllegalStateException("already verified");
        }
        verified = true;
    }

    public UUID getId() {
        return id;
    }

    public Email getEmail() {
        return email;
    }

    public boolean isVerified() {
        return verified;
    }
}

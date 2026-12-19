package com.acme.customers.domain;

import java.util.regex.Pattern;

public record Email(String value) {
    private static final Pattern SHAPE = Pattern.compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$");

    public Email {
        if (value == null || !SHAPE.matcher(value).matches()) {
            throw new IllegalArgumentException("invalid email");
        }
        value = value.toLowerCase();
    }
}

package com.acme.customers.adapter.web;

import com.acme.customers.application.RegisterCustomer;
import com.acme.customers.domain.Customer;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class CustomerController {

    record RegistrationRequest(String email, String password) {
    }

    private final RegisterCustomer registerCustomer;

    CustomerController(RegisterCustomer registerCustomer) {
        this.registerCustomer = registerCustomer;
    }

    @PostMapping("/customers")
    @ResponseStatus(HttpStatus.CREATED)
    Customer register(@RequestBody RegistrationRequest request) {
        return registerCustomer.register(request.email(), request.password());
    }
}

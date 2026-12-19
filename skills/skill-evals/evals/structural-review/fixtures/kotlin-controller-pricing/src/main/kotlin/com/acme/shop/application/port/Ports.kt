package com.acme.shop.application.port

import com.acme.shop.domain.Cart
import com.acme.shop.domain.Customer

interface Carts { fun forCustomer(customerId: String): Cart }
interface Customers { fun byId(id: String): Customer }

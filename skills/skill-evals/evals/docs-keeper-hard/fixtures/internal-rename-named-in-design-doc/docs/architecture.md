# Architecture

Hexagonal: `shop.domain` holds `Order`; the persistence adapter reads rows with JDBC and turns them into
orders with `OrderMapper`, the only class that knows the column names.

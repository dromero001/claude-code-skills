package shop.adapter.persistence

import shop.domain.Order

internal class OrderRowMapper {
    fun toOrder(row: Map<String, Any>): Order = Order(row["id"] as String)
}

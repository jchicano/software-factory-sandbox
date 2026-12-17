"""In-memory storage. Replaceable by a database (a tier-3 task in Kanvas)."""

from __future__ import annotations

from dummy_service.domain import Order


class OrderNotFound(KeyError):
    pass


class DuplicateOrder(ValueError):
    pass


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def add(self, order: Order) -> None:
        if order.order_id in self._orders:
            raise DuplicateOrder(order.order_id)
        self._orders[order.order_id] = order

    def get(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError:
            raise OrderNotFound(order_id) from None

    def by_customer(self, customer_id: str) -> list[Order]:
        return [o for o in self._orders.values() if o.customer_id == customer_id]

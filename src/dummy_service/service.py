"""Use cases: orchestrate the domain and repository, and enforce the credit limit."""

from __future__ import annotations

from collections.abc import Mapping

from dummy_service.domain import DomainError, Order, OrderLine
from dummy_service.repository import InMemoryOrderRepository


class CreditLimitExceeded(DomainError):
    pass


class OrderService:
    def __init__(self, repository: InMemoryOrderRepository, credit_limits_cents: Mapping[str, int]) -> None:
        self._repo = repository
        self._limits = dict(credit_limits_cents)

    def create_order(self, order_id: str, customer_id: str) -> Order:
        if customer_id not in self._limits:
            raise DomainError(f"unknown customer: {customer_id}")
        order = Order(order_id, customer_id)
        self._repo.add(order)
        return order

    def add_line(self, order_id: str, sku: str, quantity: int, unit_price_cents: int) -> Order:
        order = self._repo.get(order_id)
        order.add_line(OrderLine(sku, quantity, unit_price_cents))
        return order

    def outstanding_cents(self, customer_id: str) -> int:
        return sum(o.total_cents for o in self._repo.by_customer(customer_id) if o.is_outstanding)

    def available_credit_cents(self, customer_id: str) -> int:
        """Credit the customer can still use: their limit minus outstanding orders, never below zero."""
        if customer_id not in self._limits:
            raise DomainError(f"unknown customer: {customer_id}")
        return max(0, self._limits[customer_id] - self.outstanding_cents(customer_id))

    def confirm(self, order_id: str) -> Order:
        order = self._repo.get(order_id)
        limit = self._limits[order.customer_id]
        exposure = self.outstanding_cents(order.customer_id) + order.total_cents
        if exposure > limit:
            raise CreditLimitExceeded(
                f"order {order_id} would take customer {order.customer_id} to {exposure} cents (limit {limit})"
            )
        order.confirm()
        return order

    def ship(self, order_id: str) -> Order:
        order = self._repo.get(order_id)
        order.ship()
        return order

    def deliver(self, order_id: str) -> Order:
        order = self._repo.get(order_id)
        order.deliver()
        return order

    def cancel(self, order_id: str) -> Order:
        order = self._repo.get(order_id)
        order.cancel()
        return order

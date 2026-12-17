"""Business rules of an order. Knows nothing about storage or use cases."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from dummy_service.money import vat_cents

MAX_QUANTITY_PER_LINE = 1_000


class DomainError(ValueError):
    """A business rule forbids the operation."""


class OrderStatus(str, Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.DRAFT: frozenset({OrderStatus.CONFIRMED, OrderStatus.CANCELLED}),
    OrderStatus.CONFIRMED: frozenset({OrderStatus.SHIPPED, OrderStatus.CANCELLED}),
    OrderStatus.SHIPPED: frozenset({OrderStatus.DELIVERED}),
    OrderStatus.DELIVERED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}


@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise DomainError("the SKU cannot be empty")
        if not 1 <= self.quantity <= MAX_QUANTITY_PER_LINE:
            raise DomainError(f"the quantity must be between 1 and {MAX_QUANTITY_PER_LINE}")
        if self.unit_price_cents < 0:
            raise DomainError("the unit price cannot be negative")

    @property
    def net_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass
class Order:
    order_id: str
    customer_id: str
    lines: list[OrderLine] = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT

    def __post_init__(self) -> None:
        if not self.order_id.strip() or not self.customer_id.strip():
            raise DomainError("an order needs an id and a customer")

    @property
    def subtotal_cents(self) -> int:
        return sum(line.net_cents for line in self.lines)

    @property
    def vat_cents(self) -> int:
        return vat_cents(self.subtotal_cents)

    @property
    def total_cents(self) -> int:
        return self.subtotal_cents + self.vat_cents

    def add_line(self, line: OrderLine) -> None:
        """Add a line; if the SKU is already there, add up quantities (prices must match)."""
        if self.status is not OrderStatus.DRAFT:
            raise DomainError("lines can only be added to a draft order")
        for i, existing in enumerate(self.lines):
            if existing.sku == line.sku:
                if existing.unit_price_cents != line.unit_price_cents:
                    raise DomainError(f"SKU {line.sku} is already in the order at a different price")
                self.lines[i] = OrderLine(line.sku, existing.quantity + line.quantity, line.unit_price_cents)
                return
        self.lines.append(line)

    def _move(self, target: OrderStatus) -> None:
        if target not in _TRANSITIONS[self.status]:
            raise DomainError(f"cannot move from {self.status.value} to {target.value}")
        self.status = target

    def confirm(self) -> None:
        if not self.lines:
            raise DomainError("an empty order cannot be confirmed")
        self._move(OrderStatus.CONFIRMED)

    def ship(self) -> None:
        self._move(OrderStatus.SHIPPED)

    def deliver(self) -> None:
        self._move(OrderStatus.DELIVERED)

    def cancel(self) -> None:
        self._move(OrderStatus.CANCELLED)

    @property
    def is_outstanding(self) -> bool:
        """Counts against the customer's credit: confirmed or shipped, not yet delivered."""
        return self.status in (OrderStatus.CONFIRMED, OrderStatus.SHIPPED)

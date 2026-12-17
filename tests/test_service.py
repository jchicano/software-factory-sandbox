import pytest

from dummy_service.domain import DomainError, OrderStatus
from dummy_service.repository import DuplicateOrder, InMemoryOrderRepository, OrderNotFound
from dummy_service.service import CreditLimitExceeded, OrderService


@pytest.fixture
def service() -> OrderService:
    return OrderService(InMemoryOrderRepository(), {"C-1": 10_000, "C-2": 0})


def test_unknown_customer_cannot_order(service: OrderService) -> None:
    with pytest.raises(DomainError, match="unknown"):
        service.create_order("O-1", "C-9")


def test_order_ids_are_unique(service: OrderService) -> None:
    service.create_order("O-1", "C-1")
    with pytest.raises(DuplicateOrder):
        service.create_order("O-1", "C-1")


def test_missing_order_raises(service: OrderService) -> None:
    with pytest.raises(OrderNotFound):
        service.ship("nope")


def test_full_lifecycle(service: OrderService) -> None:
    service.create_order("O-1", "C-1")
    service.add_line("O-1", "A", 2, 1000)
    assert service.confirm("O-1").status is OrderStatus.CONFIRMED
    assert service.outstanding_cents("C-1") == 2420
    service.ship("O-1")
    assert service.deliver("O-1").status is OrderStatus.DELIVERED
    assert service.outstanding_cents("C-1") == 0


def test_credit_limit_counts_outstanding_orders(service: OrderService) -> None:
    service.create_order("O-1", "C-1")
    service.add_line("O-1", "A", 4, 1000)  # 4840 with VAT
    service.confirm("O-1")
    service.create_order("O-2", "C-1")
    service.add_line("O-2", "A", 5, 1000)  # 6050 with VAT: 10890 > 10000
    with pytest.raises(CreditLimitExceeded):
        service.confirm("O-2")
    assert service.cancel("O-1").status is OrderStatus.CANCELLED
    assert service.confirm("O-2").status is OrderStatus.CONFIRMED


def test_credit_limit_is_inclusive(service: OrderService) -> None:
    service.create_order("O-1", "C-2")
    service.add_line("O-1", "FREE", 1, 0)
    assert service.confirm("O-1").status is OrderStatus.CONFIRMED


def test_available_credit_subtracts_outstanding_orders(service: OrderService) -> None:
    assert service.available_credit_cents("C-1") == 10_000
    service.create_order("O-1", "C-1")
    service.add_line("O-1", "A", 4, 1000)  # 4840 with VAT
    service.confirm("O-1")
    assert service.available_credit_cents("C-1") == 5160


def test_available_credit_counts_vat(service: OrderService) -> None:
    service.create_order("O-1", "C-1")
    service.add_line("O-1", "A", 1, 8264)  # 9999 with VAT
    service.confirm("O-1")
    assert service.available_credit_cents("C-1") == 1


def test_available_credit_for_unknown_customer_is_rejected(service: OrderService) -> None:
    with pytest.raises(DomainError, match="unknown"):
        service.available_credit_cents("C-9")

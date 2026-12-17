import pytest

from dummy_service.domain import MAX_QUANTITY_PER_LINE, DomainError, Order, OrderLine, OrderStatus


def make_order() -> Order:
    return Order("O-1", "C-1")


def test_new_order_is_an_empty_draft() -> None:
    order = make_order()
    assert order.status is OrderStatus.DRAFT
    assert order.total_cents == 0


@pytest.mark.parametrize(("order_id", "customer"), [("", "C-1"), ("O-1", " ")])
def test_order_needs_id_and_customer(order_id: str, customer: str) -> None:
    with pytest.raises(DomainError):
        Order(order_id, customer)


@pytest.mark.parametrize(
    ("sku", "quantity", "price"),
    [(" ", 1, 100), ("A", 0, 100), ("A", MAX_QUANTITY_PER_LINE + 1, 100), ("A", 1, -1)],
)
def test_invalid_lines_are_rejected(sku: str, quantity: int, price: int) -> None:
    with pytest.raises(DomainError):
        OrderLine(sku, quantity, price)


def test_totals_include_vat() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 2, 1000))
    order.add_line(OrderLine("B", 1, 50))
    assert (order.subtotal_cents, order.vat_cents, order.total_cents) == (2050, 431, 2481)


def test_same_sku_merges_quantities() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 2, 1000))
    order.add_line(OrderLine("A", 3, 1000))
    assert order.lines == [OrderLine("A", 5, 1000)]


def test_same_sku_with_other_price_is_rejected() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 1, 1000))
    with pytest.raises(DomainError, match="different price"):
        order.add_line(OrderLine("A", 1, 900))


def test_empty_order_cannot_be_confirmed() -> None:
    with pytest.raises(DomainError, match="empty"):
        make_order().confirm()


def test_happy_path_lifecycle() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 1, 100))
    order.confirm()
    assert order.is_outstanding
    order.ship()
    assert order.is_outstanding
    order.deliver()
    assert order.status is OrderStatus.DELIVERED
    assert not order.is_outstanding


def test_lines_are_frozen_after_confirmation() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 1, 100))
    order.confirm()
    with pytest.raises(DomainError, match="draft"):
        order.add_line(OrderLine("B", 1, 100))


def test_shipped_order_cannot_be_cancelled() -> None:
    order = make_order()
    order.add_line(OrderLine("A", 1, 100))
    order.confirm()
    order.ship()
    with pytest.raises(DomainError, match="from shipped to cancelled"):
        order.cancel()


def test_cancelled_order_is_final() -> None:
    order = make_order()
    order.cancel()
    for move in (order.confirm, order.ship, order.deliver, order.cancel):
        with pytest.raises(DomainError):
            move()

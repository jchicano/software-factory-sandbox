"""Property tests for order totals: deterministic random cases, no extra dependencies."""

import random

import pytest

from dummy_service.domain import Order, OrderLine
from dummy_service.money import vat_cents

SEED = 20261217
CASES = 300


def random_lines(rng: random.Random, count: int) -> list[OrderLine]:
    """Lines with small SKU pools so merges happen; each SKU keeps a single price."""
    prices: dict[str, int] = {}
    lines = []
    for _ in range(count):
        sku = f"SKU-{rng.randint(1, 6)}"
        price = prices.setdefault(sku, rng.randint(0, 250_000))
        lines.append(OrderLine(sku, rng.randint(1, 50), price))
    return lines


@pytest.mark.parametrize("case", range(CASES))
def test_total_is_subtotal_plus_vat(case: int) -> None:
    rng = random.Random(SEED + case)
    order = Order("O-1", "C-1")
    for line in random_lines(rng, rng.randint(0, 12)):
        order.add_line(line)
    assert order.subtotal_cents == sum(line.net_cents for line in order.lines)
    assert order.vat_cents == vat_cents(order.subtotal_cents)
    assert order.total_cents == order.subtotal_cents + order.vat_cents


@pytest.mark.parametrize("case", range(CASES))
def test_adding_a_line_never_lowers_the_total(case: int) -> None:
    rng = random.Random(SEED * 7 + case)
    order = Order("O-1", "C-1")
    previous = order.total_cents
    for line in random_lines(rng, rng.randint(1, 12)):
        order.add_line(line)
        assert order.total_cents >= previous
        previous = order.total_cents


@pytest.mark.parametrize("case", range(CASES))
def test_line_order_does_not_change_the_total(case: int) -> None:
    rng = random.Random(SEED * 13 + case)
    lines = random_lines(rng, rng.randint(1, 12))
    shuffled = lines[:]
    rng.shuffle(shuffled)
    forward, backward = Order("O-1", "C-1"), Order("O-2", "C-1")
    for line in lines:
        forward.add_line(line)
    for line in shuffled:
        backward.add_line(line)
    assert forward.total_cents == backward.total_cents

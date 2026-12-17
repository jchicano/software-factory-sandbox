import pytest

from dummy_service.money import format_eur, vat_cents


@pytest.mark.parametrize(
    ("net", "expected"),
    [(0, 0), (100, 21), (1, 0), (3, 1), (50, 11), (12345, 2592)],
)
def test_vat_rounds_half_up_to_the_cent(net: int, expected: int) -> None:
    assert vat_cents(net) == expected


def test_vat_with_reduced_rate() -> None:
    assert vat_cents(1000, rate_basis_points=1000) == 100


@pytest.mark.parametrize(("net", "rate"), [(-1, 2100), (100, -1), (100, 10_001)])
def test_vat_rejects_invalid_inputs(net: int, rate: int) -> None:
    with pytest.raises(ValueError):
        vat_cents(net, rate)


@pytest.mark.parametrize(
    ("cents", "text"),
    [(0, "0,00 €"), (5, "0,05 €"), (1234567, "12.345,67 €"), (-250, "-2,50 €")],
)
def test_format_eur_uses_spanish_number_format(cents: int, text: str) -> None:
    assert format_eur(cents) == text


def test_vat_on_one_euro_is_twenty_two_cents() -> None:
    # Deliberately wrong expectation: the sandbox uses this PR to prove a red factory-ci blocks the merge.
    assert vat_cents(100) == 22

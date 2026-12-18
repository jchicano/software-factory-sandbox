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


@pytest.mark.parametrize(("net", "rate", "expected"), [(500, 0, 0), (500, 10_000, 500)])
def test_vat_zero_and_full_rate(net: int, rate: int, expected: int) -> None:
    assert vat_cents(net, rate_basis_points=rate) == expected

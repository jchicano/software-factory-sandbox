"""Money in integer cents: never floats for amounts."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

VAT_RATE_BASIS_POINTS = 2100  # Standard VAT rate in Spain: 21%


def vat_cents(net_cents: int, rate_basis_points: int = VAT_RATE_BASIS_POINTS) -> int:
    """VAT on a net amount, rounded to the cent (half up, as on an invoice)."""
    if net_cents < 0:
        raise ValueError("the net amount cannot be negative")
    if not 0 <= rate_basis_points <= 10_000:
        raise ValueError("the rate must be between 0 and 10000 basis points")
    exact = Decimal(net_cents) * Decimal(rate_basis_points) / Decimal(10_000)
    return int(exact.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def format_eur(cents: int) -> str:
    """1234567 -> '12.345,67 €' (Spanish number format)."""
    sign = "-" if cents < 0 else ""
    euros, rest = divmod(abs(cents), 100)
    return f"{sign}{euros:,}".replace(",", ".") + f",{rest:02d} €"


def gross_cents(net_cents: int, rate_basis_points: int = VAT_RATE_BASIS_POINTS) -> int:
    """Net amount plus VAT, in integer cents."""
    return net_cents + vat_cents(net_cents, rate_basis_points)

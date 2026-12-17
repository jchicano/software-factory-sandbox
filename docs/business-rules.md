# Order business rules

This document explains the rules enforced by the dummy order service so that anyone, person or agent, can understand them without reading the code. Every rule links to the test that covers it. Where no test covers a rule directly, it is listed as a gap at the end instead of being claimed as covered.

All amounts are integer cents. Floats are never used for money.

## Money and VAT

| # | Rule | Covered by |
|---|---|---|
| M1 | VAT is 21% by default and is computed on the net amount. | [`test_vat_rounds_half_up_to_the_cent`](../tests/test_money.py) |
| M2 | VAT is rounded to the cent, half up, as on an invoice (for example, 50 cents net gives 11 cents of VAT, and 3 cents net gives 1 cent). | [`test_vat_rounds_half_up_to_the_cent`](../tests/test_money.py) |
| M3 | A different VAT rate can be passed in basis points (1000 basis points is 10%). | [`test_vat_with_reduced_rate`](../tests/test_money.py) |
| M4 | A negative net amount, or a rate outside 0 to 10000 basis points, is rejected. | [`test_vat_rejects_invalid_inputs`](../tests/test_money.py) |
| M5 | Amounts are displayed in Spanish number format, such as `12.345,67 €`, with a leading minus sign for negative amounts. | [`test_format_eur_uses_spanish_number_format`](../tests/test_money.py) |

## Orders

| # | Rule | Covered by |
|---|---|---|
| O1 | A new order starts as an empty draft with a total of zero. | [`test_new_order_is_an_empty_draft`](../tests/test_domain.py) |
| O2 | An order needs a non-blank id and a non-blank customer. | [`test_order_needs_id_and_customer`](../tests/test_domain.py) |
| O3 | Order ids are unique; creating an order with an existing id is rejected. | [`test_order_ids_are_unique`](../tests/test_service.py) |
| O4 | Only customers with a configured credit limit can place orders. | [`test_unknown_customer_cannot_order`](../tests/test_service.py) |
| O5 | Acting on an order id that does not exist raises a not-found error. | [`test_missing_order_raises`](../tests/test_service.py) |

## Order lines

| # | Rule | Covered by |
|---|---|---|
| L1 | A line needs a non-blank SKU, a quantity between 1 and 1,000, and a unit price that is not negative. | [`test_invalid_lines_are_rejected`](../tests/test_domain.py) |
| L2 | Adding a SKU that is already in the order at the same price adds the quantities into the existing line. | [`test_same_sku_merges_quantities`](../tests/test_domain.py) |
| L3 | Adding a SKU that is already in the order at a different price is rejected. | [`test_same_sku_with_other_price_is_rejected`](../tests/test_domain.py) |
| L4 | Lines can only be added while the order is a draft. | [`test_lines_are_frozen_after_confirmation`](../tests/test_domain.py) |

## Totals

| # | Rule | Covered by |
|---|---|---|
| T1 | The subtotal is the sum of quantity times unit price over all lines. | [`test_totals_include_vat`](../tests/test_domain.py) |
| T2 | VAT is computed once on the order subtotal, not line by line, and the total is subtotal plus VAT. | [`test_totals_include_vat`](../tests/test_domain.py) |

## Lifecycle

Allowed transitions:

| From | To |
|---|---|
| draft | confirmed, cancelled |
| confirmed | shipped, cancelled |
| shipped | delivered |
| delivered | none (final) |
| cancelled | none (final) |

| # | Rule | Covered by |
|---|---|---|
| S1 | The happy path is draft, confirmed, shipped, delivered. | [`test_happy_path_lifecycle`](../tests/test_domain.py), [`test_full_lifecycle`](../tests/test_service.py) |
| S2 | An empty order cannot be confirmed. | [`test_empty_order_cannot_be_confirmed`](../tests/test_domain.py) |
| S3 | A shipped order cannot be cancelled. | [`test_shipped_order_cannot_be_cancelled`](../tests/test_domain.py) |
| S4 | A cancelled order is final: it cannot be confirmed, shipped, delivered, or cancelled again. | [`test_cancelled_order_is_final`](../tests/test_domain.py) |
| S5 | Any transition that is not listed above is rejected. | Partly covered by S3 and S4 (see gaps). |

## Credit limit

| # | Rule | Covered by |
|---|---|---|
| C1 | An order counts against the customer's credit while it is confirmed or shipped, and stops counting once it is delivered. | [`test_happy_path_lifecycle`](../tests/test_domain.py), [`test_full_lifecycle`](../tests/test_service.py) |
| C2 | Confirming an order is rejected when the customer's outstanding total plus this order's total (with VAT) would exceed the customer's credit limit. | [`test_credit_limit_counts_outstanding_orders`](../tests/test_service.py) |
| C3 | Cancelling an outstanding order frees its credit, so a previously blocked order can then be confirmed. | [`test_credit_limit_counts_outstanding_orders`](../tests/test_service.py) |
| C4 | The limit is inclusive: an exposure exactly equal to the limit is allowed. | [`test_credit_limit_is_inclusive`](../tests/test_service.py) |

## Known gaps

These rules hold in the code but no test checks them directly:

- **S5**: transitions such as confirming a delivered order, or shipping a draft, are not tested individually.
- **L2 limit**: merging a repeated SKU must still respect the 1,000 units per line limit. The merged line is revalidated, so the merge is rejected, but no test covers it.
- **L4 after cancellation**: adding a line to a cancelled order is rejected, but the existing test only covers a confirmed order.
- **Zero price**: a unit price of zero is accepted, but no test states this explicitly.

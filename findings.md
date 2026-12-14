# Findings: payment reconciliation

Tests in `tests/test_reconcile.py` cover the two finance rules at the top of `reconcile.py`.
Run them with `uv run --no-project --with pytest pytest tests`.

Against the original code: **8 passed, 4 failed**. Every failure is a real bug in `reconcile.py`.

## Rule 1: `find_unsettled`, settled only when id AND amount match

| Test | Expected | Got |
|---|---|---|
| `p2` paid 2500, processor line says 2400 | `['p2']` (unsettled) | `[]` |

- **Wrong result:** the loop compares only `payment_id`. A line with the right id but a different
  amount counts as settled. That hides real mismatches from finance.
- **Too slow:** it checks every settlement for every payment (O(n × m)). A real night has
  50,000 × 50,000 lines, which is up to 2.5 billion comparisons.

**Fix:** build a set of `(payment_id, amount_cents)` from the settlement file, then keep the payments
whose pair is not in it. Checking each payment is O(1), so the whole run is O(n + m). The output still
follows the order of `payments`.

## Rule 2: `merchant_fee_cents`, whole cents, half up

| Amount | Rate | Exact fee | Expected | Got | Cause |
|---|---|---|---|---|---|
| 250 | "1" | 2.5 | 3 | 2 | `round()` rounds halves to even |
| 50 | "1" | 0.5 | 1 | 0 | `round()` rounds halves to even |
| 1500 | "2.3" | 34.5 | 35 | 34 | `float("2.3")` is slightly low, so 1500 × 2.3 / 100 = 34.4999… |

There are two separate problems:

1. Python's `round()` rounds halves to the nearest even number, not up.
2. `float` can't store most decimal rates exactly. The 1500 × "2.3" case shows that just changing
   how you round isn't enough, for example `int(x + 0.5)`. The value is already wrong before rounding.

**Fix:** do the calculation with `Decimal`, built from the rate text, and round with
`quantize(Decimal(1), rounding=ROUND_HALF_UP)`.

## After the fix

- `tests/`: 12 passed.
- `python3 check/check.py`: T1 2/2 (including 50,000 lines in under 5 s), T2 2/2.

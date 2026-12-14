import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reconcile import find_unsettled, merchant_fee_cents


def pay(pid, cents):
    return {"payment_id": pid, "amount_cents": cents}


# Rule 1: settled only when id AND amount match.

def test_same_id_and_amount_is_settled():
    assert find_unsettled([pay("p1", 1000)], [pay("p1", 1000)]) == []


def test_missing_settlement_is_unsettled():
    assert find_unsettled([pay("p1", 1000)], []) == ["p1"]


def test_same_id_different_amount_is_unsettled():
    assert find_unsettled([pay("p2", 2500)], [pay("p2", 2400)]) == ["p2"]


def test_mismatch_line_plus_matching_line_is_settled():
    assert find_unsettled([pay("p1", 1000)], [pay("p1", 900), pay("p1", 1000)]) == []


def test_keeps_payments_order():
    payments = [pay("c", 3), pay("a", 1), pay("b", 2)]
    assert find_unsettled(payments, [pay("a", 1)]) == ["c", "b"]


# Rule 2: fee = amount x rate / 100, whole cents, half up.

@pytest.mark.parametrize("amount, rate, expected", [
    (1000, "2.9", 29),   # exact
    (1740, "2.9", 50),   # 50.46 -> 50
    (1750, "2.9", 51),   # 50.75 -> 51
    (250, "1", 3),       # 2.5 -> 3 (banker's rounding gives 2)
    (50, "1", 1),        # 0.5 -> 1 (banker's rounding gives 0)
    (1500, "2.3", 35),   # 34.5 exactly; float math gives 34.4999...
    (0, "2.9", 0),
])
def test_merchant_fee_rounds_half_up(amount, rate, expected):
    assert merchant_fee_cents(amount, rate) == expected

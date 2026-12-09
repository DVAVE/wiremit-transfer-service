from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_brief_examples(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_accepts_floats_and_ints():
    assert calculate_fee(100) == Decimal("3.00")
    assert calculate_fee(66.67) == Decimal("2.00")


def test_cents_are_kept_not_rounded_to_dollars():
    assert calculate_fee("75.00") == Decimal("2.25")


def test_rounds_half_up_to_cents():
    # 3% of 88.50 = 2.655 -> 2.66
    assert calculate_fee("88.50") == Decimal("2.66")


def test_minimum_fee_applies_at_boundary():
    # 3% of 66.66 = 1.9998, below the 2.00 minimum
    assert calculate_fee("66.66") == Decimal("2.00")


@pytest.mark.parametrize("bad", ["9.99", "1000.01", "0", "-5", "abc", None, "NaN"])
def test_invalid_amounts_rejected(bad):
    with pytest.raises(ValueError):
        calculate_fee(bad)
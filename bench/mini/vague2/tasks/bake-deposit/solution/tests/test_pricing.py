import pytest

from bakebook.pricing import deposit_cents, percent_of, price


def test_percent_rounds_half_up():
    assert percent_of(5, 50) == 3
    assert percent_of(3360, 10) == 336


def test_one_line_per_item():
    bill = price({"SOUR": 2, "BAGU": 1})
    assert [line.label for line in bill.lines] == ["2 x Sourdough loaf", "1 x Baguette"]
    assert bill.total_cents == 1620


def test_bulk_discount():
    bill = price({"CROI": 12})
    assert bill.lines[-1].label == "bulk 10% off Croissant"
    assert bill.total_cents == 3360 - 336


def test_eleven_is_not_bulk():
    assert len(price({"CROI": 11}).lines) == 1


def test_deposit():
    assert deposit_cents(2000) == 0
    assert deposit_cents(5000) == 0
    assert deposit_cents(10000) == 2500


def test_empty_order():
    with pytest.raises(ValueError):
        price({})

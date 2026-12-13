from datetime import date

from lenddesk.fines import FINE_CAP_CENTS, fine_cents, half_up, money

DUE = date(2027, 3, 1)


def test_on_time_is_free():
    assert fine_cents(DUE, DUE) == 0
    assert fine_cents(DUE, date(2027, 2, 27)) == 0


def test_capped():
    assert fine_cents(DUE, date(2027, 9, 1)) == FINE_CAP_CENTS


def test_staff_free():
    assert fine_cents(DUE, date(2027, 4, 1), "staff") == 0


def test_half_up():
    assert half_up(25) == 13
    assert half_up(500) == 250


def test_money():
    assert money(125) == "1.25"
    assert money(5) == "0.05"

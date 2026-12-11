"""F7: late fees."""
from datetime import date, timedelta

import pytest

pytestmark = pytest.mark.feature("F7")


def test_return_on_due_day_is_free(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("return", "m1", "111", "--on", "2026-03-16") == (0, ["returned"])


def test_late_return_shows_fee(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("return", "m1", "111", "--on", "2026-03-19") == (0, ["returned, fee 0.75"])


def test_fee_capped_at_ten(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    late = (date(2026, 3, 16) + timedelta(days=100)).isoformat()
    assert seeded("return", "m1", "111", "--on", late) == (0, ["returned, fee 10.00"])


def test_balance_starts_at_zero(seeded):
    assert seeded("balance", "m1") == (0, ["0.00"])


def test_balance_adds_up(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("borrow", "m1", "222", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-19")
    seeded("return", "m1", "222", "--on", "2026-03-26")
    assert seeded("balance", "m1") == (0, ["3.25"])
    assert seeded("balance", "m2") == (0, ["0.00"])


def test_balance_of_unknown_member(seeded):
    assert seeded("balance", "zz") == (2, [])

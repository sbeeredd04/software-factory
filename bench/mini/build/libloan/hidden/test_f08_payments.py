"""F8: fees block borrowing, and paying them off."""
import pytest

pytestmark = pytest.mark.feature("F8")


def _owe(lib, return_day):
    lib("borrow", "m1", "111", "--on", "2026-03-02")
    lib("return", "m1", "111", "--on", return_day)


def test_owing_five_blocks_borrowing(seeded):
    _owe(seeded, "2026-04-05")  # 20 days late: 5.00
    assert seeded("borrow", "m1", "222", "--on", "2026-04-05") == (5, [])


def test_owing_less_than_five_does_not_block(seeded):
    _owe(seeded, "2026-04-04")  # 19 days late: 4.75
    assert seeded("borrow", "m1", "222", "--on", "2026-04-04") == (0, ["due 2026-04-18"])


def test_paying_lowers_balance_and_unblocks(seeded):
    _owe(seeded, "2026-04-05")
    assert seeded("pay", "m1", "2") == (0, ["balance 3.00"])
    assert seeded("balance", "m1") == (0, ["3.00"])
    assert seeded("borrow", "m1", "222", "--on", "2026-04-06")[0] == 0


def test_pay_with_cents(seeded):
    _owe(seeded, "2026-04-05")
    assert seeded("pay", "m1", "1.25") == (0, ["balance 3.75"])


def test_paying_more_than_owed_refused(seeded):
    _owe(seeded, "2026-03-19")
    assert seeded("pay", "m1", "1.00") == (2, [])
    assert seeded("balance", "m1") == (0, ["0.75"])


@pytest.mark.parametrize("amount", ["abc", "0", "1.234", "-1"])
def test_bad_amount_refused(seeded, amount):
    _owe(seeded, "2026-04-05")
    assert seeded("pay", "m1", amount) == (2, [])


def test_fees_reported_before_no_copy(seeded):
    _owe(seeded, "2026-04-05")
    seeded("borrow", "m2", "444", "--on", "2026-04-05")
    assert seeded("borrow", "m1", "444", "--on", "2026-04-05") == (5, [])

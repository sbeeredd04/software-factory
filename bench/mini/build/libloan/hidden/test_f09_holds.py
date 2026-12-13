"""F9: holds."""
import pytest

pytestmark = pytest.mark.feature("F9")


@pytest.fixture
def out(seeded):
    """m1 has the only copy of 111."""
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    return seeded


def test_hold_refused_when_a_copy_is_free(seeded):
    assert seeded("hold", "m1", "111") == (2, [])


def test_hold_positions(out):
    assert out("hold", "m2", "111") == (0, ["hold placed, position 1"])
    assert out("hold", "m3", "111") == (0, ["hold placed, position 2"])


def test_return_says_who_it_is_held_for(out):
    out("hold", "m2", "111")
    assert out("return", "m1", "111", "--on", "2026-03-05") == (0, ["returned", "held for m2"])


def test_held_copy_not_lent_to_others(out):
    out("hold", "m2", "111")
    out("hold", "m3", "111")
    out("return", "m1", "111", "--on", "2026-03-05")
    assert out("borrow", "m3", "111", "--on", "2026-03-05") == (3, [])
    assert out("borrow", "m1", "111", "--on", "2026-03-05") == (3, [])


def test_member_it_is_held_for_can_borrow(out):
    out("hold", "m2", "111")
    out("hold", "m3", "111")
    out("return", "m1", "111", "--on", "2026-03-05")
    assert out("borrow", "m2", "111", "--on", "2026-03-06") == (0, ["due 2026-03-20"])
    assert out("return", "m2", "111", "--on", "2026-03-07") == (0, ["returned", "held for m3"])


def test_duplicate_hold_refused(out):
    out("hold", "m2", "111")
    assert out("hold", "m2", "111") == (2, [])


def test_hold_on_own_loan_refused(out):
    assert out("hold", "m1", "111") == (2, [])


def test_hold_by_unknown_member_refused(out):
    assert out("hold", "zz", "111") == (2, [])


def test_return_without_holds_has_one_line(out):
    assert out("return", "m1", "111", "--on", "2026-03-05") == (0, ["returned"])

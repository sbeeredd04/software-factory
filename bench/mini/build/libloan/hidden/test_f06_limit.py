"""F6: loan limit."""
import pytest

pytestmark = pytest.mark.feature("F6")


def _three(lib, member="m1"):
    for isbn in ("111", "222", "333"):
        assert lib("borrow", member, isbn, "--on", "2026-03-02")[0] == 0


def test_fourth_loan_refused(seeded):
    _three(seeded)
    assert seeded("borrow", "m1", "444", "--on", "2026-03-02") == (4, [])


def test_returned_books_do_not_count(seeded):
    _three(seeded)
    seeded("return", "m1", "333", "--on", "2026-03-03")
    assert seeded("borrow", "m1", "444", "--on", "2026-03-03") == (0, ["due 2026-03-17"])


def test_limit_is_per_member(seeded):
    _three(seeded)
    assert seeded("borrow", "m2", "444", "--on", "2026-03-02")[0] == 0


def test_limit_reported_before_no_copy(seeded):
    _three(seeded)
    seeded("borrow", "m2", "444", "--on", "2026-03-02")
    assert seeded("borrow", "m1", "444", "--on", "2026-03-02") == (4, [])

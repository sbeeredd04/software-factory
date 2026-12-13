"""F5: return a book."""
import pytest

pytestmark = pytest.mark.feature("F5")


def test_return_prints_returned(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("return", "m1", "111", "--on", "2026-03-10") == (0, ["returned"])


def test_returned_copy_can_be_borrowed_again(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-05")
    assert seeded("borrow", "m2", "111", "--on", "2026-03-06") == (0, ["due 2026-03-20"])


def test_return_of_book_not_on_loan(seeded):
    assert seeded("return", "m1", "111", "--on", "2026-03-05") == (2, [])


def test_return_twice_refused(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-05")
    assert seeded("return", "m1", "111", "--on", "2026-03-06") == (2, [])


def test_return_by_another_member_refused(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("return", "m2", "111", "--on", "2026-03-05") == (2, [])

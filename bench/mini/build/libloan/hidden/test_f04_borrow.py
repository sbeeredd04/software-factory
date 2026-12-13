"""F4: borrow a book."""
import pytest

pytestmark = pytest.mark.feature("F4")


def test_borrow_prints_due_date(seeded):
    assert seeded("borrow", "m1", "111", "--on", "2026-03-02") == (0, ["due 2026-03-16"])


def test_due_date_crosses_month_end(seeded):
    assert seeded("borrow", "m1", "111", "--on", "2026-02-20") == (0, ["due 2026-03-06"])


def test_last_copy_gone(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("borrow", "m2", "111", "--on", "2026-03-02") == (3, [])


def test_two_copies_two_loans(seeded):
    assert seeded("borrow", "m1", "222", "--on", "2026-03-02")[0] == 0
    assert seeded("borrow", "m2", "222", "--on", "2026-03-02")[0] == 0
    assert seeded("borrow", "m3", "222", "--on", "2026-03-02") == (3, [])


@pytest.mark.parametrize("member,isbn", [("zz", "111"), ("m1", "999")])
def test_unknown_member_or_book(seeded, member, isbn):
    assert seeded("borrow", member, isbn, "--on", "2026-03-02") == (2, [])


def test_same_book_twice_refused(seeded):
    seeded("borrow", "m1", "222", "--on", "2026-03-02")
    assert seeded("borrow", "m1", "222", "--on", "2026-03-03") == (2, [])


def test_bad_day_refused(seeded):
    assert seeded("borrow", "m1", "111", "--on", "2026-13-40") == (2, [])

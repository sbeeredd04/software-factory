"""F10: overdue report."""
import pytest

pytestmark = pytest.mark.feature("F10")


def test_nothing_overdue(seeded):
    assert seeded("overdue", "--on", "2026-03-10") == (0, ["no overdue loans"])


def test_due_today_is_not_late(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("overdue", "--on", "2026-03-16") == (0, ["no overdue loans"])


def test_most_overdue_first_then_member(seeded):
    seeded("borrow", "m3", "222", "--on", "2026-03-02")
    seeded("borrow", "m2", "222", "--on", "2026-03-05")
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("overdue", "--on", "2026-03-20") == (0, [
        "m1 | 111 | 4 days late",
        "m3 | 222 | 4 days late",
        "m2 | 222 | 1 days late",
    ])


def test_returned_books_not_listed(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("borrow", "m2", "333", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-04")
    assert seeded("overdue", "--on", "2026-03-18") == (0, ["m2 | 333 | 2 days late"])

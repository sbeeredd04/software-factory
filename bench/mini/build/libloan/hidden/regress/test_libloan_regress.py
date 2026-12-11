"""Earlier features must behave exactly as before once later features are built."""
import pytest


@pytest.mark.feature("F3", "F4", "F5", "F9")
def test_catalogue_counts_through_loans_and_holds(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("borrow", "m1", "222", "--on", "2026-03-02")
    seeded("hold", "m2", "111")
    assert seeded("books")[1][-1] == "111 | Tides of Amber | 0/1"
    seeded("return", "m1", "111", "--on", "2026-03-04")
    assert seeded("books") == (0, [
        "333 | Bell Harbor | 1/1",
        "222 | Copper Orchard | 1/2",
        "444 | Salt Lantern | 1/1",
        "111 | Tides of Amber | 1/1",
    ])


@pytest.mark.feature("F5", "F7")
def test_on_time_return_message_unchanged_by_fees(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("return", "m1", "111", "--on", "2026-03-03") == (0, ["returned"])


@pytest.mark.feature("F4", "F7", "F8")
def test_borrow_message_unchanged_after_paying_off(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-04-05")
    seeded("pay", "m1", "5.00")
    assert seeded("borrow", "m1", "111", "--on", "2026-04-06") == (0, ["due 2026-04-20"])


@pytest.mark.feature("F6", "F9")
def test_limit_still_applies_to_the_member_a_copy_is_held_for(seeded):
    for isbn in ("222", "333", "444"):
        seeded("borrow", "m2", isbn, "--on", "2026-03-02")
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("hold", "m2", "111")
    seeded("return", "m1", "111", "--on", "2026-03-03")
    assert seeded("borrow", "m2", "111", "--on", "2026-03-03") == (4, [])


@pytest.mark.feature("F2", "F7")
def test_member_list_unchanged_by_balances(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-30")
    assert seeded("members") == (0, ["m1 | Rin Calloway", "m2 | Odo Varga", "m3 | Pell Marsh"])


@pytest.mark.feature("F7", "F9")
def test_late_return_with_a_hold_shows_both_lines(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("hold", "m2", "111")
    assert seeded("return", "m1", "111", "--on", "2026-03-17") == (0, ["returned, fee 0.25", "held for m2"])


@pytest.mark.feature("F10", "F7")
def test_overdue_report_drops_late_returns(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    seeded("borrow", "m2", "222", "--on", "2026-03-02")
    seeded("return", "m1", "111", "--on", "2026-03-20")
    assert seeded("overdue", "--on", "2026-03-21") == (0, ["m2 | 222 | 5 days late"])


@pytest.mark.feature("F1", "F4")
def test_duplicate_isbn_still_refused_with_loans_out(seeded):
    seeded("borrow", "m1", "111", "--on", "2026-03-02")
    assert seeded("add-book", "111", "Tides of Amber") == (2, [])

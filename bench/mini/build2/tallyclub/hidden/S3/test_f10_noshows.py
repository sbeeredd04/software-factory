"""F10: check-in and no-shows."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F10")
def test_checkin_on_the_booked_day(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    assert seeded("checkin", "B1", on="2027-03-02") == (0, ["checked in B1"])


@pytest.mark.feature("F10")
@pytest.mark.parametrize("day", [T, "2027-03-03"])
def test_checkin_on_another_day_refused(seeded, day):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    assert seeded("checkin", "B1", on=day)[0] == 2


@pytest.mark.feature("F10")
def test_checkin_refusals(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c2", "2027-03-02", "10", on=T)
    seeded("cancel", "B2", on=T)
    assert seeded("checkin", "B2", on="2027-03-02")[0] == 2
    assert seeded("checkin", "B9", on="2027-03-02")[0] == 2
    seeded("checkin", "B1", on="2027-03-02")
    assert seeded("checkin", "B1", on="2027-03-02")[0] == 2


@pytest.mark.feature("F10")
def test_checked_in_booking_cannot_be_cancelled(seeded):
    seeded("book", "m1", "c1", T, "10", on=T)
    seeded("checkin", "B1", on=T)
    assert seeded("cancel", "B1", on=T)[0] == 2
    assert seeded("balance", "m1", on=T) == (0, ["31.00"])


@pytest.mark.feature("F10")
def test_noshow_counted_once_the_day_has_gone(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c1", "2027-03-03", "10", on=T)
    assert seeded("noshows", "m2", on="2027-03-03") == (0, ["1"])
    assert seeded("noshows", "m2", on="2027-03-04") == (0, ["2"])


@pytest.mark.feature("F10")
def test_checked_in_and_cancelled_are_not_noshows(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m2", "c1", "2027-03-05", "10", on=T)
    seeded("cancel", "B3", on=T)
    seeded("checkin", "B1", on="2027-03-02")
    assert seeded("noshows", "m2", on="2027-03-06") == (0, ["1"])


@pytest.mark.feature("F10")
def test_two_noshows_leave_one_upcoming_booking(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c1", "2027-03-03", "10", on=T)
    assert seeded("book", "m2", "c1", "2027-03-05", "10", on="2027-03-04")[0] == 0
    assert seeded("book", "m2", "c1", "2027-03-06", "10", on="2027-03-04")[0] == 2


@pytest.mark.feature("F10")
def test_one_noshow_keeps_the_tier_limit(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    assert seeded("book", "m2", "c1", "2027-03-04", "10", on="2027-03-03")[0] == 0
    assert seeded("book", "m2", "c1", "2027-03-05", "10", on="2027-03-03")[0] == 0


@pytest.mark.feature("F10")
def test_noshow_lookback_around_season_start(club):
    club("add-court", "c1")
    club("join", "m4", "Kit Arden", "--tier", "plus", on="2027-01-20")
    club("topup", "m4", "40.00", on="2027-01-20")
    assert club("book", "m4", "c1", "2027-02-01", "10", on="2027-01-20")[0] == 0
    assert club("book", "m4", "c1", "2027-02-02", "10", on="2027-01-20")[0] == 0
    assert club("book", "m4", "c1", "2027-03-02", "10", on="2027-02-25")[0] == 0
    assert club("noshows", "m4", on="2027-03-03") == (0, ["3"])
    assert club("noshows", "m4", on="2027-03-04") == (0, ["2"])


@pytest.mark.feature("F10")
def test_noshow_lookback_across_new_year(club):
    club("add-court", "c1")
    club("join", "m4", "Kit Arden", "--tier", "elite", on="2026-12-01")
    club("topup", "m4", "20.00", on="2026-12-01")
    assert club("book", "m4", "c1", "2026-12-05", "10", on="2026-12-01")[0] == 0
    assert club("book", "m4", "c1", "2026-12-20", "10", on="2026-12-01")[0] == 0
    assert club("noshows", "m4", on="2027-01-10") == (0, ["1"])


@pytest.mark.feature("F10")
def test_noshows_of_unknown_member_refused(seeded):
    assert seeded("noshows", "zz", on=T)[0] == 2

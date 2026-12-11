"""F4: how far ahead and how many upcoming bookings, by tier."""
import pytest

T = "2027-03-01"  # Monday
DAYS = ["2027-03-02", "2027-03-03", "2027-03-04", "2027-03-05", "2027-03-08", "2027-03-09", "2027-03-10"]


@pytest.mark.feature("F4")
@pytest.mark.parametrize("member, last_day", [("m1", "2027-03-08"), ("m2", "2027-03-15"), ("m3", "2027-03-29")])
def test_furthest_day_allowed(seeded, member, last_day):
    assert seeded("book", member, "c1", last_day, "10", on=T)[0] == 0


@pytest.mark.feature("F4")
@pytest.mark.parametrize("member, too_far", [("m1", "2027-03-09"), ("m2", "2027-03-16"), ("m3", "2027-03-30")])
def test_beyond_window_refused(seeded, member, too_far):
    assert seeded("book", member, "c1", too_far, "10", on=T)[0] == 2


@pytest.mark.feature("F4")
@pytest.mark.parametrize("member, allowed", [("m1", 2), ("m2", 4), ("m3", 6)])
def test_upcoming_limit_by_tier(seeded, member, allowed):
    for day in DAYS[:allowed]:
        assert seeded("book", member, "c1", day, "10", on=T)[0] == 0
    assert seeded("book", member, "c1", DAYS[allowed], "10", on=T)[0] == 2


@pytest.mark.feature("F4")
def test_cancelled_booking_frees_a_place(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    seeded("cancel", "B2", on=T)
    assert seeded("book", "m1", "c1", "2027-03-04", "10", on=T)[0] == 0


@pytest.mark.feature("F4")
def test_past_bookings_no_longer_count(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    assert seeded("book", "m1", "c1", "2027-03-04", "10", on="2027-03-03")[0] == 0


@pytest.mark.feature("F4")
def test_booking_for_today_still_counts(seeded):
    seeded("book", "m1", "c1", T, "8", on=T)
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    assert seeded("book", "m1", "c1", "2027-03-03", "10", on=T)[0] == 2

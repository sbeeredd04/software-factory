"""F3: booking a court hour."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F3")
def test_booking_confirms_number_and_price(seeded):
    assert seeded("book", "m1", "c1", "2027-03-03", "10", on=T) == (0, ["booked B1, paid 9.00"])


@pytest.mark.feature("F3")
def test_numbers_follow_booking_order(seeded):
    assert seeded("book", "m1", "c1", "2027-03-03", "10", on=T) == (0, ["booked B1, paid 9.00"])
    assert seeded("book", "m2", "c2", "2027-03-03", "10", on=T) == (0, ["booked B2, paid 5.75"])
    assert seeded("book", "m3", "c3", "2027-03-03", "10", on=T) == (0, ["booked B3, paid 2.00"])


@pytest.mark.feature("F3")
def test_numbers_never_reused(seeded):
    seeded("book", "m1", "c1", "2027-03-04", "10", on=T)
    seeded("cancel", "B1", on=T)
    assert seeded("book", "m2", "c1", "2027-03-04", "10", on=T) == (0, ["booked B2, paid 5.75"])


@pytest.mark.feature("F3")
def test_taken_court_hour_refused(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    assert seeded("book", "m2", "c1", "2027-03-03", "10", on=T)[0] == 2
    assert seeded("book", "m2", "c1", "2027-03-03", "11", on=T)[0] == 0
    assert seeded("book", "m3", "c2", "2027-03-03", "10", on=T)[0] == 0


@pytest.mark.feature("F3")
def test_member_cannot_be_on_two_courts_at_once(seeded):
    seeded("book", "m3", "c1", "2027-03-03", "10", on=T)
    assert seeded("book", "m3", "c2", "2027-03-03", "10", on=T)[0] == 2
    assert seeded("book", "m3", "c2", "2027-03-04", "10", on=T)[0] == 0


@pytest.mark.feature("F3")
def test_day_gone_refused_but_today_allowed(seeded):
    assert seeded("book", "m1", "c1", "2027-02-28", "10", on=T)[0] == 2
    assert seeded("book", "m1", "c1", T, "8", on=T)[0] == 0


@pytest.mark.feature("F3")
@pytest.mark.parametrize("hour, code", [("6", 2), ("22", 2), ("7", 0), ("21", 0), ("ten", 2), ("-1", 2)])
def test_opening_hours(seeded, hour, code):
    assert seeded("book", "m3", "c1", "2027-03-03", hour, on=T)[0] == code


@pytest.mark.feature("F3")
def test_unknown_member_or_court_refused(seeded):
    assert seeded("book", "zz", "c1", "2027-03-03", "10", on=T)[0] == 2
    assert seeded("book", "m1", "c9", "2027-03-03", "10", on=T)[0] == 2


@pytest.mark.feature("F3")
def test_refused_booking_takes_no_money(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    assert seeded("book", "m2", "c1", "2027-03-03", "10", on=T)[0] == 2
    assert seeded("balance", "m2", on=T) == (0, ["40.00"])

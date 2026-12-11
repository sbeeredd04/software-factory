"""F12: court usage."""
import pytest

T = "2027-03-01"


@pytest.mark.feature("F12")
def test_usage_most_hours_first(seeded):
    seeded("book", "m1", "c2", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c2", "2027-03-03", "10", on=T)
    seeded("book", "m3", "c1", "2027-03-02", "11", on=T)
    seeded("book", "m3", "c3", "2027-03-10", "9", on=T)
    assert seeded("usage", "2027-03-01", "2027-03-09", on=T) == (0, ["c2 2", "c1 1", "c3 0"])


@pytest.mark.feature("F12")
def test_usage_ties_by_court_name(seeded):
    seeded("book", "m3", "c3", "2027-03-02", "10", on=T)
    seeded("book", "m1", "c1", "2027-03-02", "11", on=T)
    assert seeded("usage", "2027-03-01", "2027-03-09", on=T) == (0, ["c1 1", "c3 1", "c2 0"])


@pytest.mark.feature("F12")
def test_usage_days_inclusive_and_cancelled_left_out(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    seeded("book", "m2", "c2", "2027-03-05", "10", on=T)
    seeded("book", "m3", "c3", "2027-03-04", "10", on=T)
    seeded("book", "m3", "c3", "2027-03-06", "10", on=T)
    seeded("cancel", "B3", on=T)
    assert seeded("usage", "2027-03-02", "2027-03-05", on=T) == (0, ["c1 1", "c2 1", "c3 0"])


@pytest.mark.feature("F12")
def test_reversed_range_refused(seeded):
    assert seeded("usage", "2027-03-05", "2027-03-02", on=T)[0] == 2

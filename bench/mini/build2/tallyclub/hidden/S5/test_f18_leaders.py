"""F18: the leader board."""
import pytest

T = "2027-03-01"  # Monday


def _play(club):
    club("book", "m1", "c1", "2027-03-02", "10", on=T)
    club("book", "m1", "c1", "2027-03-03", "10", on=T)
    club("book", "m2", "c2", "2027-03-02", "11", on=T)
    club("book", "m3", "c3", "2027-03-02", "12", on=T)
    club("book", "m3", "c3", "2027-03-03", "12", on=T)
    for booking in ("B1", "B3", "B4"):
        assert club("checkin", booking, on="2027-03-02")[0] == 0
    assert club("checkin", "B2", on="2027-03-03")[0] == 0


@pytest.mark.feature("F18")
def test_leaders_ranked_by_checked_in_hours(seeded):
    _play(seeded)
    assert seeded("leaders", "2027-03-01", "2027-03-09", on="2027-03-10") == (0, ["m1 2", "m2 1", "m3 1"])


@pytest.mark.feature("F18")
def test_leaders_days_inclusive(seeded):
    _play(seeded)
    assert seeded("leaders", "2027-03-03", "2027-03-03", on="2027-03-10") == (0, ["m1 1"])


@pytest.mark.feature("F18")
def test_nobody_checked_in_prints_nothing(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "10", on=T)
    assert seeded("leaders", "2027-03-01", "2027-03-09", on="2027-03-10") == (0, [])


@pytest.mark.feature("F18")
def test_reversed_range_refused(seeded):
    assert seeded("leaders", "2027-03-09", "2027-03-01", on=T)[0] == 2

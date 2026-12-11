"""F8: the day sheet."""
import pytest

T = "2027-03-01"


@pytest.mark.feature("F8")
def test_sheet_ordered_by_hour_then_court(seeded):
    seeded("book", "m1", "c2", "2027-03-03", "18", on=T)
    seeded("book", "m2", "c1", "2027-03-03", "18", on=T)
    seeded("book", "m3", "c3", "2027-03-03", "9", on=T)
    seeded("book", "m2", "c3", "2027-03-04", "10", on=T)
    assert seeded("sheet", "2027-03-03", on=T) == (0, ["09:00 c3 m3", "18:00 c1 m2", "18:00 c2 m1"])


@pytest.mark.feature("F8")
def test_sheet_leaves_out_cancelled(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m2", "c2", "2027-03-03", "11", on=T)
    seeded("cancel", "B1", on=T)
    assert seeded("sheet", "2027-03-03", on=T) == (0, ["11:00 c2 m2"])


@pytest.mark.feature("F8")
def test_quiet_day_prints_nothing(seeded):
    assert seeded("sheet", "2027-03-03", on=T) == (0, [])


@pytest.mark.feature("F8")
def test_bad_day_refused(seeded):
    assert seeded("sheet", "March 3", on=T)[0] == 2

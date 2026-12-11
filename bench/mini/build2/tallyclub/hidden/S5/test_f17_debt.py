"""F17: running a tab."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F17")
def test_plus_member_may_go_into_debt(seeded):
    seeded("join", "m5", "Ivo Stern", "--tier", "plus", on=T)
    assert seeded("book", "m5", "c1", "2027-03-02", "10", on=T) == (0, ["booked B1, paid 5.75"])
    assert seeded("balance", "m5", on=T) == (0, ["-5.75"])


@pytest.mark.feature("F17")
def test_plus_may_reach_the_floor_exactly(seeded):
    seeded("join", "m5", "Ivo Stern", "--tier", "plus", on=T)
    assert seeded("topup", "m5", "4.26", on=T) == (0, ["balance 4.26"])
    assert seeded("book", "m5", "c1", "2027-03-02", "18", "--guest", "Gus Hale", on=T) == (0, ["booked B1, paid 14.63"])
    assert seeded("book", "m5", "c1", "2027-03-03", "18", "--guest", "Gus Hale", on=T)[0] == 0
    assert seeded("balance", "m5", on=T) == (0, ["-25.00"])
    assert seeded("book", "m5", "c1", "2027-03-04", "10", on=T)[0] == 2
    assert seeded("balance", "m5", on=T) == (0, ["-25.00"])


@pytest.mark.feature("F17")
def test_plus_floor_is_never_crossed(seeded):
    seeded("join", "m5", "Ivo Stern", "--tier", "plus", on=T)
    seeded("book", "m5", "c1", "2027-03-02", "18", "--guest", "Gus Hale", on=T)
    assert seeded("book", "m5", "c1", "2027-03-03", "18", "--guest", "Gus Hale", on=T)[0] == 2
    assert seeded("book", "m5", "c1", "2027-03-03", "10", on=T)[0] == 0
    assert seeded("balance", "m5", on=T) == (0, ["-20.38"])
    assert seeded("book", "m5", "c1", "2027-03-04", "10", on=T)[0] == 2


@pytest.mark.feature("F17")
def test_basic_member_stays_at_zero(seeded):
    seeded("join", "m4", "Kit Arden", on=T)
    seeded("topup", "m4", "5.00", on=T)
    assert seeded("book", "m4", "c1", "2027-03-02", "10", on=T)[0] == 2
    assert seeded("balance", "m4", on=T) == (0, ["5.00"])


@pytest.mark.feature("F17")
def test_elite_member_may_go_deeper(seeded):
    seeded("join", "m6", "Lu Fenn", "--tier", "elite", on=T)
    for day in ("2027-03-02", "2027-03-03", "2027-03-04", "2027-03-05", "2027-03-08", "2027-03-09"):
        assert seeded("book", "m6", "c1", day, "18", "--guest", "Gus Hale", on=T)[0] == 0
    assert seeded("balance", "m6", on=T) == (0, ["-54.00"])


@pytest.mark.feature("F17")
def test_debt_follows_the_booked_days_season(seeded):
    seeded("join", "m5", "Ivo Stern", on=T)
    seeded("set-tier", "m5", "plus", "--season", "summer", on=T)
    assert seeded("book", "m5", "c1", "2027-06-01", "10", on="2027-05-31") == (0, ["booked B1, paid 5.75"])
    assert seeded("book", "m5", "c2", "2027-05-31", "10", on="2027-05-31")[0] == 2
    assert seeded("balance", "m5", on="2027-05-31") == (0, ["-5.75"])


@pytest.mark.feature("F17")
def test_statement_and_topup_with_debt(seeded):
    seeded("join", "m5", "Ivo Stern", "--tier", "plus", on=T)
    seeded("book", "m5", "c1", "2027-03-02", "10", on=T)
    assert seeded("statement", "m5", on=T) == (0, ["2027-03-01 booking B1 -5.75 -5.75"])
    assert seeded("topup", "m5", "10.00", on=T) == (0, ["balance 4.25"])

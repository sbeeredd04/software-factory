"""F6: cancelling and refunds."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F6")
def test_cancel_well_ahead_gives_everything_back(seeded):
    seeded("book", "m1", "c1", "2027-03-05", "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 13.50"])
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])


@pytest.mark.feature("F6")
def test_cancel_two_days_before(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 6.75"])
    assert seeded("balance", "m1", on=T) == (0, ["33.25"])


@pytest.mark.feature("F6")
def test_cancel_day_before_gives_half_rounded(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 4.31"])
    assert seeded("balance", "m2", on=T) == (0, ["35.68"])


@pytest.mark.feature("F6")
def test_cancel_on_the_day_gives_nothing(seeded):
    seeded("book", "m1", "c1", T, "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 0.00"])
    assert seeded("balance", "m1", on=T) == (0, ["26.50"])


@pytest.mark.feature("F6")
def test_elite_cancel_day_before(seeded):
    seeded("book", "m3", "c1", "2027-03-02", "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 3.00"])


@pytest.mark.feature("F6")
def test_elite_cancel_on_the_day(seeded):
    seeded("book", "m3", "c1", T, "18", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 1.50"])


@pytest.mark.feature("F6")
def test_notice_counts_from_the_cancel_day(seeded):
    seeded("book", "m1", "c1", "2027-03-05", "10", on=T)
    assert seeded("cancel", "B1", on="2027-03-04") == (0, ["cancelled B1, refund 4.50"])


@pytest.mark.feature("F6")
def test_cancel_refusals(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    assert seeded("cancel", "B9", on=T)[0] == 2
    assert seeded("cancel", "B2", on="2027-03-03")[0] == 2
    seeded("cancel", "B1", on=T)
    assert seeded("cancel", "B1", on=T)[0] == 2
    assert seeded("balance", "m1", on=T) == (0, ["35.50"])


@pytest.mark.feature("F6")
def test_cancelled_hour_can_be_booked_again(seeded):
    seeded("book", "m1", "c1", "2027-03-04", "10", on=T)
    seeded("cancel", "B1", on=T)
    assert seeded("book", "m2", "c1", "2027-03-04", "10", on=T) == (0, ["booked B2, paid 5.75"])


@pytest.mark.feature("F6")
def test_refund_follows_the_booked_days_season(seeded):
    seeded("set-tier", "m1", "elite", "--season", "summer", on="2027-05-31")
    assert seeded("book", "m1", "c1", "2027-06-01", "18", on="2027-05-31") == (0, ["booked B1, paid 3.00"])
    assert seeded("cancel", "B1", on="2027-05-31") == (0, ["cancelled B1, refund 3.00"])


@pytest.mark.feature("F6")
def test_refund_ignores_todays_season(seeded):
    seeded("set-tier", "m1", "elite", "--season", "spring", on="2027-05-31")
    assert seeded("book", "m1", "c1", "2027-06-01", "18", on="2027-05-31") == (0, ["booked B1, paid 13.50"])
    assert seeded("cancel", "B1", on="2027-05-31") == (0, ["cancelled B1, refund 6.75"])

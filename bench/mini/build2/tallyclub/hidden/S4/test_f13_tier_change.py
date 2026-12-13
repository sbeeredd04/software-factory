"""F13: changing a member's tier."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F13")
def test_set_tier_confirms_and_shows(seeded):
    assert seeded("set-tier", "m1", "plus", on=T) == (0, ["m1 is now plus"])
    assert seeded("members", on=T) == (0, ["m1 plus Rin Calloway", "m2 plus Odo Varga", "m3 elite Pell Marsh"])


@pytest.mark.feature("F13")
def test_new_bookings_use_the_new_tier(seeded):
    seeded("set-tier", "m1", "elite", on=T)
    assert seeded("book", "m1", "c1", "2027-03-02", "10", on=T) == (0, ["booked B1, paid 2.00"])


@pytest.mark.feature("F13")
def test_booking_keeps_the_price_paid(seeded):
    seeded("book", "m1", "c1", "2027-03-05", "10", on=T)
    seeded("set-tier", "m1", "elite", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 9.00"])
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])


@pytest.mark.feature("F13")
def test_refund_uses_tier_after_change(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "18", on=T)
    seeded("set-tier", "m1", "elite", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 13.50"])


@pytest.mark.feature("F13")
def test_downgrade_shrinks_the_limit(seeded):
    for day in ("2027-03-02", "2027-03-03", "2027-03-04"):
        seeded("book", "m3", "c1", day, "10", on=T)
    seeded("set-tier", "m3", "basic", on=T)
    assert seeded("book", "m3", "c1", "2027-03-05", "10", on=T)[0] == 2


@pytest.mark.feature("F13")
def test_upgrade_widens_the_window(seeded):
    seeded("set-tier", "m1", "plus", on=T)
    assert seeded("book", "m1", "c1", "2027-03-15", "10", on=T)[0] == 0


@pytest.mark.feature("F13")
def test_set_tier_refusals(seeded):
    assert seeded("set-tier", "zz", "plus", on=T)[0] == 2
    assert seeded("set-tier", "m1", "gold", on=T)[0] == 2
    assert seeded("members", on=T) == (0, ["m1 basic Rin Calloway", "m2 plus Odo Varga", "m3 elite Pell Marsh"])


@pytest.mark.feature("F13")
def test_set_tier_without_season_sets_all(seeded):
    assert seeded("set-tier", "m1", "elite", "--season", "summer", on=T)[0] == 0
    assert seeded("members", on="2027-07-01")[1][0] == "m1 elite Rin Calloway"
    assert seeded("set-tier", "m1", "plus", on=T) == (0, ["m1 is now plus"])
    assert seeded("members", on="2027-07-01")[1][0] == "m1 plus Rin Calloway"
    assert seeded("members", on="2027-01-01")[1][0] == "m1 plus Rin Calloway"

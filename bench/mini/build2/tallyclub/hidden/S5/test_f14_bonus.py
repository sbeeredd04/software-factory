"""F14: top-up bonus."""
import pytest

T = "2027-03-02"


@pytest.mark.feature("F14")
def test_bonus_on_fifty(seeded):
    assert seeded("topup", "m1", "50.00", on=T) == (0, ["balance 95.00"])


@pytest.mark.feature("F14")
def test_no_bonus_below_fifty(seeded):
    assert seeded("topup", "m1", "49.99", on=T) == (0, ["balance 89.99"])


@pytest.mark.feature("F14")
def test_bonus_rounds_half_up(seeded):
    assert seeded("topup", "m1", "55.55", on=T) == (0, ["balance 101.11"])


@pytest.mark.feature("F14")
def test_elite_bonus(seeded):
    assert seeded("topup", "m3", "50.00", on=T) == (0, ["balance 97.50"])


@pytest.mark.feature("F14")
def test_statement_shows_bonus_after_its_topup(seeded):
    seeded("topup", "m1", "50.00", on=T)
    assert seeded("statement", "m1", on=T) == (0, [
        "2027-03-01 topup +40.00 40.00",
        "2027-03-02 topup +50.00 90.00",
        "2027-03-02 bonus +5.00 95.00",
    ])


@pytest.mark.feature("F14")
def test_bonus_follows_the_current_tier(seeded):
    seeded("set-tier", "m1", "elite", on=T)
    assert seeded("topup", "m1", "60.00", on=T) == (0, ["balance 109.00"])


@pytest.mark.feature("F14")
def test_bonus_uses_todays_season(seeded):
    seeded("set-tier", "m1", "elite", "--season", "summer", on=T)
    assert seeded("topup", "m1", "50.00", on="2027-07-01") == (0, ["balance 97.50"])
    assert seeded("topup", "m1", "50.00", on="2027-09-01") == (0, ["balance 152.50"])

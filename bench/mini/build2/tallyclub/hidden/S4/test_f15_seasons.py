"""F15: tiers by season, and the data file that records them."""
import pytest

T = "2027-03-01"
ALL_PLUS = {"winter": "plus", "spring": "plus", "summer": "plus", "autumn": "plus"}


@pytest.mark.feature("F15")
def test_set_tier_for_one_season(seeded):
    assert seeded("set-tier", "m1", "elite", "--season", "summer", on=T) == (0, ["m1 is now elite in summer"])


@pytest.mark.feature("F15")
@pytest.mark.parametrize("day, tier", [("2026-11-30", "plus"), ("2026-12-01", "elite"), ("2027-01-15", "elite"),
                                       ("2027-02-28", "elite"), ("2027-03-01", "plus")])
def test_winter_runs_across_new_year(seeded, day, tier):
    seeded("set-tier", "m2", "elite", "--season", "winter", on=T)
    assert seeded("members", on=day)[1][1] == f"m2 {tier} Odo Varga"


@pytest.mark.feature("F15")
def test_unknown_season_refused(seeded):
    assert seeded("set-tier", "m1", "elite", "--season", "monsoon", on=T)[0] == 2


@pytest.mark.feature("F15")
def test_file_records_a_tier_per_season(club):
    club("join", "m1", "Rin Calloway", "--tier", "plus", on=T)
    club("set-tier", "m1", "elite", "--season", "winter", on=T)
    data = club.read()
    assert data["format"] == 2
    assert data["members"]["m1"]["tiers"] == {"winter": "elite", "spring": "plus", "summer": "plus", "autumn": "plus"}
    assert "tier" not in data["members"]["m1"]


@pytest.mark.feature("F15")
def test_old_member_gets_one_season_changed(club):
    club.write({"members": {"m7": {"name": "Ada Quill", "tier": "plus"}}})
    assert club("set-tier", "m7", "elite", "--season", "summer", on=T) == (0, ["m7 is now elite in summer"])
    assert club("members", on="2027-07-01") == (0, ["m7 elite Ada Quill"])
    assert club("members", on=T) == (0, ["m7 plus Ada Quill"])

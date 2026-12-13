"""F1: members, tiers and the member list."""
import pytest

T = "2027-03-01"


@pytest.mark.feature("F1")
def test_join_confirms(club):
    assert club("join", "m1", "Rin Calloway", on=T) == (0, ["joined m1"])


@pytest.mark.feature("F1")
def test_members_listed_by_id_as_text_with_tier(club):
    club("join", "m2", "Odo Varga", "--tier", "plus", on=T)
    club("join", "m10", "Ada Quill", "--tier", "elite", on=T)
    club("join", "m1", "Rin Calloway", on=T)
    assert club("members", on=T) == (0, ["m1 basic Rin Calloway", "m10 elite Ada Quill", "m2 plus Odo Varga"])


@pytest.mark.feature("F1")
def test_duplicate_id_refused(club):
    club("join", "m1", "Rin Calloway", on=T)
    assert club("join", "m1", "Someone Else", on=T)[0] == 2
    assert club("members", on=T) == (0, ["m1 basic Rin Calloway"])


@pytest.mark.feature("F1")
@pytest.mark.parametrize("member, name", [("", "Rin Calloway"), ("  ", "Rin Calloway"), ("m1", ""), ("m1", "   ")])
def test_blank_id_or_name_refused(club, member, name):
    assert club("join", member, name, on=T)[0] == 2
    assert club("members", on=T) == (0, [])


@pytest.mark.feature("F1")
def test_unknown_tier_refused(club):
    assert club("join", "m1", "Rin Calloway", "--tier", "gold", on=T)[0] == 2
    assert club("members", on=T) == (0, [])


@pytest.mark.feature("F1")
def test_member_list_shows_tier_for_todays_season(seeded):
    seeded("set-tier", "m1", "elite", "--season", "summer", on=T)
    assert seeded("members", on="2027-07-01") == (0, ["m1 elite Rin Calloway", "m2 plus Odo Varga", "m3 elite Pell Marsh"])
    assert seeded("members", on="2027-05-31") == (0, ["m1 basic Rin Calloway", "m2 plus Odo Varga", "m3 elite Pell Marsh"])

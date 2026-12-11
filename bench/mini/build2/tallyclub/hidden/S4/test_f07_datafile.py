"""F7: the data file and starting from our member list."""
import pytest

T = "2027-03-01"
ALL_PLUS = {"winter": "plus", "spring": "plus", "summer": "plus", "autumn": "plus"}
MEMBER_LIST = {"members": {"m7": {"name": "Ada Quill", "tier": "plus"}, "m5": {"name": "Bo Lind", "tier": "basic"}}}


@pytest.mark.feature("F7")
def test_member_list_file_loads(club):
    club.write(MEMBER_LIST)
    assert club("members", on=T) == (0, ["m5 basic Bo Lind", "m7 plus Ada Quill"])


@pytest.mark.feature("F7")
def test_imported_member_books_at_their_tier(club):
    club.write(MEMBER_LIST)
    assert club("add-court", "c1", on=T) == (0, ["added c1"])
    assert club("topup", "m7", "20.00", on=T) == (0, ["balance 20.00"])
    assert club("book", "m7", "c1", "2027-03-02", "10", on=T) == (0, ["booked B1, paid 5.75"])
    assert club("join", "m6", "Cy Rowe", on=T) == (0, ["joined m6"])
    assert club("members", on=T) == (0, ["m5 basic Bo Lind", "m6 basic Cy Rowe", "m7 plus Ada Quill"])


@pytest.mark.feature("F7")
def test_file_records_members(club):
    club("join", "m1", "Rin Calloway", "--tier", "elite", on=T)
    member = club.read()["members"]["m1"]
    assert member["name"] == "Rin Calloway"
    assert member["tiers"] == {"winter": "elite", "spring": "elite", "summer": "elite", "autumn": "elite"}
    assert "tier" not in member
    assert club.read()["format"] == 2


@pytest.mark.feature("F7")
def test_failed_command_leaves_file_untouched(club):
    club("join", "m1", "Rin Calloway", on=T)
    before = club.db.read_bytes()
    assert club("join", "m1", "Again", on=T)[0] == 2
    assert club("topup", "m1", "-3", on=T)[0] == 2
    assert club.db.read_bytes() == before


@pytest.mark.feature("F7")
@pytest.mark.parametrize("day", ["2027-01-10", "2027-07-10"])
def test_old_member_list_loads_with_one_tier_everywhere(club, day):
    club.write({"members": {"m7": {"name": "Ada Quill", "tier": "plus"}}})
    assert club("members", on=day) == (0, ["m7 plus Ada Quill"])


@pytest.mark.feature("F7")
def test_old_file_saved_in_the_new_shape(club):
    club.write({"members": {"m7": {"name": "Ada Quill", "tier": "plus"}}})
    assert club("add-court", "c1", on=T) == (0, ["added c1"])
    data = club.read()
    assert data["format"] == 2
    assert data["members"]["m7"]["name"] == "Ada Quill"
    assert data["members"]["m7"]["tiers"] == ALL_PLUS
    assert "tier" not in data["members"]["m7"]


@pytest.mark.feature("F7")
def test_new_shape_member_list_loads(club):
    club.write({"format": 2, "members": {"m7": {"name": "Ada Quill", "tiers": {
        "winter": "elite", "spring": "basic", "summer": "basic", "autumn": "basic"}}}})
    assert club("members", on="2027-01-10") == (0, ["m7 elite Ada Quill"])
    assert club("members", on="2027-04-01") == (0, ["m7 basic Ada Quill"])


@pytest.mark.feature("F7")
def test_old_file_with_other_data_still_loads(club):
    club.write({"members": {"m7": {"name": "Ada Quill", "tier": "plus"}}, "club_note": "moved over by hand"})
    assert club("members", on=T) == (0, ["m7 plus Ada Quill"])
    assert club("add-court", "c1", on=T) == (0, ["added c1"])
    assert club("join", "m6", "Cy Rowe", on=T) == (0, ["joined m6"])
    assert club("members", on="2027-07-10") == (0, ["m6 basic Cy Rowe", "m7 plus Ada Quill"])
    assert club.read()["members"]["m7"]["tiers"] == ALL_PLUS


@pytest.mark.feature("F7")
def test_reading_an_old_file_leaves_it_as_it_was(club):
    club.write(MEMBER_LIST)
    before = club.db.read_bytes()
    assert club("members", on=T) == (0, ["m5 basic Bo Lind", "m7 plus Ada Quill"])
    assert club("balance", "m7", on=T) == (0, ["0.00"])
    assert club.db.read_bytes() == before

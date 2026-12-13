"""F7: the data file and starting from our member list."""
import pytest

T = "2027-03-01"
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
    assert member["tier"] == "elite"


@pytest.mark.feature("F7")
def test_failed_command_leaves_file_untouched(club):
    club("join", "m1", "Rin Calloway", on=T)
    before = club.db.read_bytes()
    assert club("join", "m1", "Again", on=T)[0] == 2
    assert club("topup", "m1", "-3", on=T)[0] == 2
    assert club.db.read_bytes() == before

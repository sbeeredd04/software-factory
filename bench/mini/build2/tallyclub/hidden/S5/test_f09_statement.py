"""F9: the member statement."""
import pytest

T = "2027-03-01"


@pytest.mark.feature("F9")
def test_statement_lists_movements_in_order(seeded):
    seeded("book", "m1", "c1", "2027-03-05", "10", on=T)
    seeded("cancel", "B1", on="2027-03-04")
    assert seeded("statement", "m1", on="2027-03-04") == (0, [
        "2027-03-01 topup +40.00 40.00",
        "2027-03-01 booking B1 -9.00 31.00",
        "2027-03-04 refund B1 +4.50 35.50",
    ])


@pytest.mark.feature("F9")
def test_nothing_back_adds_no_line(seeded):
    seeded("book", "m1", "c1", T, "10", on=T)
    seeded("cancel", "B1", on=T)
    assert seeded("statement", "m1", on=T) == (0, ["2027-03-01 topup +40.00 40.00", "2027-03-01 booking B1 -9.00 31.00"])


@pytest.mark.feature("F9")
def test_statement_shows_only_that_member(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "10", on=T)
    assert seeded("statement", "m1", on=T) == (0, ["2027-03-01 topup +40.00 40.00"])


@pytest.mark.feature("F9")
def test_new_member_statement_is_empty(club):
    club("join", "m4", "Kit Arden", on=T)
    assert club("statement", "m4", on=T) == (0, [])


@pytest.mark.feature("F9")
def test_unknown_member_refused(seeded):
    assert seeded("statement", "zz", on=T)[0] == 2

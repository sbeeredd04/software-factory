from datetime import date

import pytest

from lenddesk.catalog import sample_catalog
from lenddesk.loans import Desk
from lenddesk.members import Members

MON = date(2027, 3, 1)
TUE = date(2027, 3, 2)


def make_desk():
    members = Members()
    members.add("C1", "Ada Fenn")
    members.add("C2", "Tom Reed")
    members.add("C3", "Ivy Marsh")
    members.add("C4", "Ned Lowe", "child")
    return Desk(sample_catalog(), members)


def tide_all_out():
    desk = make_desk()
    desk.checkout("C1", "B001", MON)
    desk.checkout("C4", "B002", MON)
    return desk


# req: R01
def test_place_hold_when_all_copies_out():
    desk = tide_all_out()
    desk.place_hold("C2", "TIDE", MON)
    assert "C2" in desk.holds("TIDE")


# req: R02
def test_holds_lists_cards():
    desk = tide_all_out()
    assert desk.holds("TIDE") == []
    desk.place_hold("C2", "TIDE", MON)
    assert desk.holds("TIDE") == ["C2"]


# req: R03
def test_queue_is_first_come_first_served():
    desk = tide_all_out()
    desk.place_hold("C3", "TIDE", MON)
    desk.place_hold("C2", "TIDE", TUE)
    assert desk.holds("TIDE") == ["C3", "C2"]
    desk.checkin("B002", TUE)
    with pytest.raises(ValueError):
        desk.checkout("C2", "B002", TUE)
    desk.checkout("C3", "B002", TUE)


# req: R04
def test_no_hold_while_copy_on_shelf():
    desk = make_desk()
    with pytest.raises(ValueError):
        desk.place_hold("C2", "MOSS", MON)


# req: R05
def test_returned_copy_kept_for_first_waiting():
    desk = tide_all_out()
    desk.place_hold("C2", "TIDE", MON)
    desk.checkin("B001", TUE)
    with pytest.raises(ValueError):
        desk.checkout("C3", "B001", TUE)


# req: R05
def test_kept_copy_not_on_shelf():
    desk = tide_all_out()
    desk.place_hold("C2", "TIDE", MON)
    desk.checkin("B001", TUE)
    assert desk.available("TIDE") == []


# req: R06
def test_holder_can_borrow_kept_copy():
    desk = tide_all_out()
    desk.place_hold("C2", "TIDE", MON)
    desk.checkin("B001", TUE)
    loan = desk.checkout("C2", "B001", TUE)
    assert loan.card == "C2"
    desk.checkin("B001", date(2027, 3, 3))
    assert [item.barcode for item in desk.available("TIDE")] == ["B001"]


# req: R07
def test_no_second_hold_on_same_title():
    desk = tide_all_out()
    desk.place_hold("C2", "TIDE", MON)
    with pytest.raises(ValueError):
        desk.place_hold("C2", "TIDE", TUE)


# req: R07
def test_no_hold_on_title_already_borrowed():
    desk = tide_all_out()
    with pytest.raises(ValueError):
        desk.place_hold("C1", "TIDE", MON)


# req: R08
def test_unknown_card_or_title():
    desk = tide_all_out()
    with pytest.raises(ValueError):
        desk.place_hold("C9", "TIDE", MON)
    with pytest.raises(ValueError):
        desk.place_hold("C2", "NOPE", MON)


# req: R09
def test_return_without_holds_goes_back_on_shelf():
    desk = tide_all_out()
    desk.checkin("B001", TUE)
    assert [item.barcode for item in desk.available("TIDE")] == ["B001"]
    desk.checkout("C3", "B001", TUE)

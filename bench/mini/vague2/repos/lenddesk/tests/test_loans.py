from datetime import date

import pytest

from lenddesk.loans import MAX_RENEWALS, due_date

MON = date(2027, 3, 1)


def test_book_due_in_21_days():
    assert due_date("book", MON) == date(2027, 3, 22)


def test_dvd_due_in_3_days():
    assert due_date("dvd", date(2027, 3, 3)) == date(2027, 3, 6)


def test_checkout_and_checkin(desk):
    loan = desk.checkout("C1", "B001", MON)
    assert desk.on_loan("B001")
    assert [item.barcode for item in desk.available("TIDE")] == ["B002"]
    closed, fine = desk.checkin("B001", date(2027, 3, 10))
    assert closed is loan
    assert fine == 0
    assert not desk.on_loan("B001")


def test_cannot_lend_twice(desk):
    desk.checkout("C1", "B001", MON)
    with pytest.raises(ValueError):
        desk.checkout("C2", "B001", MON)


def test_child_loan_limit(desk):
    for barcode in ("B001", "B003", "B004", "D001"):
        desk.checkout("C2", barcode, MON)
    with pytest.raises(ValueError):
        desk.checkout("C2", "B002", MON)


def test_closed_on_sunday(desk):
    with pytest.raises(ValueError):
        desk.checkout("C1", "B001", date(2027, 3, 7))


def test_renew_limit(desk):
    desk.checkout("C1", "B003", MON)
    for _ in range(MAX_RENEWALS):
        desk.renew("B003", date(2027, 3, 2))
    with pytest.raises(ValueError):
        desk.renew("B003", date(2027, 3, 2))


def test_unknown_card(desk):
    with pytest.raises(ValueError):
        desk.checkout("C9", "B001", MON)

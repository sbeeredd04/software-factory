"""F4: the waiting room queue."""
import pytest

pytestmark = pytest.mark.feature("F4")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_queue_by_arrival(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:30")
    clinic("checkin", "A1", "09:05")
    clinic("checkin", "A2", "09:01")
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P1 | 3"])


def test_same_arrival_earlier_booking_first(clinic):
    clinic("book", "P1", MON, "10:00")
    clinic("book", "P2", MON, "09:00")
    clinic("checkin", "A1", "08:50")
    clinic("checkin", "A2", "08:50")
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P1 | 3"])


def test_only_that_day(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", TUE, "09:00")
    clinic("checkin", "A1", "08:55")
    clinic("checkin", "A2", "08:55")
    assert clinic("queue", TUE) == (0, ["1 | A2 | P2 | 3"])


def test_booked_but_not_arrived_not_listed(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("queue", MON) == (0, ["no one waiting"])


def test_bad_day(clinic):
    assert clinic("queue", "2026-02-31") == (2, [])


def test_full_new_order(clinic):
    clinic("add-patient", "P4", "Eve Ruiz")
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:30")
    clinic("book", "P3", MON, "10:00")
    clinic("checkin", "A1", "09:20")
    clinic("checkin", "A2", "09:25")
    clinic("walkin", "P10", MON, "09:05")
    clinic("checkin", "A3", "09:50")
    clinic("walkin", "P4", MON, "09:40", "--triage", "2")
    assert clinic("queue", MON) == (
        0,
        ["1 | A5 | P4 | 2", "2 | A2 | P2 | 3", "3 | A3 | P3 | 3", "4 | A4 | P10 | 3", "5 | A1 | P1 | 3"],
    )


def test_late_checkin_changes_order(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:30")
    clinic("checkin", "A1", "09:20")
    clinic("checkin", "A2", "09:25")
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P1 | 3"])

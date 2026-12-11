"""F3: check patients in when they arrive."""
import pytest

pytestmark = pytest.mark.feature("F3")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_checkin_shows_place(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("checkin", "A1", "08:55") == (0, ["waiting 1"])


def test_earlier_arrival_goes_ahead(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    assert clinic("checkin", "A1", "09:00") == (0, ["waiting 1"])
    assert clinic("checkin", "A2", "08:58") == (0, ["waiting 1"])


def test_later_arrival_waits(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("checkin", "A1", "08:50")
    assert clinic("checkin", "A2", "09:05") == (0, ["waiting 2"])


def test_schedule_shows_waiting(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | waiting"])


def test_checkin_twice_refused(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    assert clinic("checkin", "A1", "08:56") == (2, [])


def test_unknown_appointment(clinic):
    assert clinic("checkin", "A9", "09:00") == (2, [])


def test_bad_time(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("checkin", "A1", "9.00") == (2, [])
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | booked"])


def test_seen_patient_cannot_check_in(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    clinic("next", MON)
    assert clinic("checkin", "A1", "09:20") == (2, [])

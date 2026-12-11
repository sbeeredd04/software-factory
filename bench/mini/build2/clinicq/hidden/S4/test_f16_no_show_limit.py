"""F16: patients who keep missing appointments cannot book."""
import json

import pytest

pytestmark = pytest.mark.feature("F16")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def no_show(clinic, pid, day):
    clinic("book", pid, day, "09:00")
    assert clinic("close-day", day)[0] == 0


def test_two_recent_no_shows_block(clinic):
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("book", "P1", WED, "10:00") == (4, [])


def test_one_no_show_allowed(clinic):
    no_show(clinic, "P1", MON)
    assert clinic("book", "P1", WED, "10:00") == (0, ["booked A2"])


def test_ninety_day_window(clinic):
    no_show(clinic, "P1", WED)
    no_show(clinic, "P1", THU)
    assert clinic("book", "P1", "2026-06-01", "10:00") == (4, [])
    assert clinic("book", "P1", "2026-06-02", "10:00") == (0, ["booked A3"])


def test_block_comes_before_taken_slot(clinic):
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    clinic("book", "P2", WED, "09:00")
    assert clinic("book", "P1", WED, "09:00") == (4, [])


def test_bad_input_comes_before_block(clinic):
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("book", "P1", SAT, "09:00") == (2, [])


def test_late_cancels_do_not_count(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("book", "P1", WED, "09:00")
    clinic("cancel", "A1", TUE, "08:00")
    clinic("cancel", "A2", WED, "08:00")
    assert clinic("book", "P1", THU, "09:00") == (0, ["booked A3"])


def test_other_patients_unaffected(clinic):
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("book", "P2", WED, "10:00") == (0, ["booked A3"])


def test_existing_booking_still_checks_in(clinic):
    clinic("book", "P1", WED, "10:00")
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("checkin", "A1", "09:55") == (0, ["waiting 1"])


def test_no_shows_in_an_old_file_count(cq):
    old = {
        "patients": {"P1": {"name": "Ada Moss", "balance": "50.00"}},
        "appointments": {
            "A1": {"patient": "P1", "day": MON, "time": "09:00", "status": "no-show", "checkin": None},
            "A2": {"patient": "P1", "day": TUE, "time": "09:00", "status": "no-show", "checkin": None},
        },
    }
    cq.db.write_text(json.dumps(old), encoding="utf-8")
    assert cq("book", "P1", WED, "09:00") == (4, [])
    assert cq("book", "P1", "2026-06-02", "09:00") == (0, ["booked A3"])


def test_cancellations_in_an_old_file_are_not_no_shows(cq):
    old = {
        "patients": {"P1": {"name": "Ada Moss", "balance": "25.00"}},
        "appointments": {
            "A1": {"patient": "P1", "day": MON, "time": "09:00", "status": "no-show", "checkin": None},
            "A2": {"patient": "P1", "day": TUE, "time": "09:00", "status": "cancelled", "checkin": None},
        },
    }
    cq.db.write_text(json.dumps(old), encoding="utf-8")
    assert cq("book", "P1", WED, "09:00") == (0, ["booked A3"])

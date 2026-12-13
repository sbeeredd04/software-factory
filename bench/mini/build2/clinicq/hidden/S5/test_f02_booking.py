"""F2: book appointments and show the day schedule."""
import json

import pytest

pytestmark = pytest.mark.feature("F2")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_numbers_count_up(clinic):
    assert clinic("book", "P1", MON, "09:00") == (0, ["booked A1"])
    assert clinic("book", "P2", TUE, "09:00") == (0, ["booked A2"])


def test_unknown_patient(clinic):
    assert clinic("book", "P9", MON, "09:00") == (2, [])


@pytest.mark.parametrize(
    "day,time",
    [
        (SAT, "09:00"),
        ("2026-03-08", "10:00"),
        (MON, "09:10"),
        (MON, "07:45"),
        (MON, "17:00"),
        (MON, "9:00"),
        (MON, "24:00"),
        ("2026-02-30", "09:00"),
        ("02-03-2026", "09:00"),
    ],
)
def test_bad_day_or_time(clinic, day, time):
    assert clinic("book", "P1", day, time) == (2, [])


@pytest.mark.parametrize("time", ["08:00", "16:45"])
def test_first_and_last_slot(clinic, time):
    assert clinic("book", "P1", MON, time) == (0, ["booked A1"])


def test_slot_taken(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("book", "P2", MON, "09:00") == (3, [])


def test_next_slot_free(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("book", "P2", MON, "09:15") == (0, ["booked A2"])


def test_one_appointment_per_day(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("book", "P1", MON, "11:00") == (2, [])


def test_same_day_rule_comes_before_taken_slot(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("book", "P1", MON, "09:00") == (2, [])


def test_refused_booking_uses_no_number(clinic):
    clinic("book", "P1", SAT, "09:00")
    assert clinic("book", "P1", MON, "09:00") == (0, ["booked A1"])


def test_schedule_by_time(clinic):
    clinic("book", "P2", MON, "10:00")
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P3", TUE, "09:00")
    assert clinic("schedule", MON) == (0, ["09:00 | A2 | P1 | booked", "10:00 | A1 | P2 | booked"])


def test_empty_schedule(clinic):
    assert clinic("schedule", MON) == (0, ["no appointments"])


def test_schedule_bad_day(clinic):
    assert clinic("schedule", "2026-13-01") == (2, [])


def test_data_file_format(clinic):
    clinic("book", "P1", MON, "09:30")
    appt = json.loads(clinic.db.read_text())["appointments"]["A1"]
    expected = {"patient": "P1", "day": MON, "time": "09:30", "status": "booked", "checkin": None, "minutes": 15}
    assert {key: appt.get(key) for key in expected} == expected

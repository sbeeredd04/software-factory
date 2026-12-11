"""F14: long (30 minute) appointments."""
import json

import pytest

pytestmark = pytest.mark.feature("F14")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_long_blocks_next_slot(clinic):
    assert clinic("book", "P1", MON, "09:00", "--long") == (0, ["booked A1"])
    assert clinic("book", "P2", MON, "09:15") == (3, [])
    assert clinic("book", "P2", MON, "09:30") == (0, ["booked A2"])


def test_long_cannot_run_into_a_booking(clinic):
    clinic("book", "P1", MON, "09:15")
    assert clinic("book", "P2", MON, "09:00", "--long") == (3, [])
    assert clinic("book", "P2", MON, "08:30", "--long") == (0, ["booked A2"])


def test_last_long_start(clinic):
    assert clinic("book", "P1", MON, "16:45", "--long") == (2, [])
    assert clinic("book", "P1", MON, "16:30", "--long") == (0, ["booked A1"])


def test_long_visit_fee(clinic):
    clinic("book", "P1", MON, "09:00", "--long")
    clinic("checkin", "A1", "08:55")
    clinic("next", MON)
    assert clinic("balance", "P1") == (0, ["120.00"])


def test_long_basic_share_and_claim(clinic):
    clinic("set-plan", "P1", "basic")
    clinic("book", "P1", MON, "09:00", "--long")
    clinic("checkin", "A1", "08:55", "--triage", "2")
    clinic("next", MON)
    assert clinic("balance", "P1") == (0, ["23.63"])
    assert clinic("claims", MON) == (0, ["A1 | P1 | basic | 133.87", "total 133.87"])


def test_long_urgent_after_july(clinic):
    clinic("set-plan", "P1", "basic")
    clinic("book", "P1", "2026-07-01", "09:00", "--long")
    clinic("checkin", "A1", "08:55", "--triage", "1")
    clinic("next", "2026-07-01")
    assert clinic("balance", "P1") == (0, ["37.50"])


def test_cancel_long_frees_both_slots(clinic):
    clinic("book", "P1", TUE, "09:00", "--long")
    clinic("cancel", "A1", MON, "08:00")
    assert clinic("book", "P2", TUE, "09:15") == (0, ["booked A2"])


def test_long_in_data_file(clinic):
    clinic("book", "P1", MON, "09:00", "--long")
    assert json.loads(clinic.db.read_text())["appointments"]["A1"]["minutes"] == 30


def test_schedule_shows_start_time(clinic):
    clinic("book", "P1", MON, "09:00", "--long")
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | booked"])

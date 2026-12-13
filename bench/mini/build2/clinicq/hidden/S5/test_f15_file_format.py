"""F15: data file format version 2; old files still load."""
import json

import pytest

pytestmark = pytest.mark.feature("F15")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"

OLD = {
    "patients": {
        "P1": {"name": "Ada Moss", "balance": "12.50"},
        "P2": {"name": "Bo Lind", "balance": "0.00"},
    },
    "appointments": {
        "A1": {"patient": "P1", "day": MON, "time": "09:00", "status": "seen", "checkin": "08:55"},
        "A2": {"patient": "P2", "day": MON, "time": "09:30", "status": "booked", "checkin": None},
    },
}


@pytest.fixture
def old(cq):
    cq.db.write_text(json.dumps(OLD), encoding="utf-8")
    return cq


def saved(cq):
    return json.loads(cq.db.read_text(encoding="utf-8"))


def test_old_balances_load(old):
    assert old("balance", "P1") == (0, ["12.50"])
    assert old("patients") == (0, ["P1 | Ada Moss | 12.50", "P2 | Bo Lind | 0.00"])


def test_old_schedule_loads(old):
    assert old("schedule", MON) == (0, ["09:00 | A1 | P1 | seen", "09:30 | A2 | P2 | booked"])


def test_old_appointments_still_hold_their_slots(old):
    old("add-patient", "P3", "Cy Hart")
    assert old("book", "P3", MON, "09:30") == (3, [])
    assert old("book", "P3", MON, "08:45", "--long") == (3, [])
    assert old("book", "P3", MON, "09:15") == (0, ["booked A3"])


def test_numbering_continues(old):
    assert old("book", "P1", TUE, "09:00") == (0, ["booked A3"])


def test_rewritten_as_version_2(old):
    old("book", "P1", TUE, "09:00")
    data = saved(old)
    assert data["version"] == 2
    assert data["patients"]["P1"]["balance_cents"] == 1250
    assert data["patients"]["P2"]["balance_cents"] == 0
    assert "balance" not in data["patients"]["P1"]
    assert data["appointments"]["A1"]["minutes"] == 15
    assert data["appointments"]["A2"]["status"] == "booked"
    assert data["appointments"]["A3"]["minutes"] == 15


def test_old_patient_can_pay(old):
    assert old("pay", "P1", "12.50", TUE) == (0, ["balance 0.00"])
    assert saved(old)["patients"]["P1"]["balance_cents"] == 0


def test_old_booking_can_be_seen(old):
    assert old("checkin", "A2", "09:25") == (0, ["waiting 1"])
    assert old("next", MON) == (0, ["calling A2 P2"])
    assert old("balance", "P2") == (0, ["80.00"])


def test_new_file_is_version_2(cq):
    cq("add-patient", "P1", "Ada Moss")
    data = saved(cq)
    assert data["version"] == 2
    assert data["patients"]["P1"]["balance_cents"] == 0


OLD_MIXED = {
    "patients": {
        "P1": {"name": "Ada Moss", "balance": "0.00"},
        "P2": {"name": "Bo Lind", "balance": "0.00"},
        "P3": {"name": "Cy Hart", "balance": "0.00"},
    },
    "appointments": {
        "A1": {"patient": "P1", "day": MON, "time": "09:00", "status": "cancelled", "checkin": None},
        "A2": {"patient": "P2", "day": MON, "time": "09:15", "status": "waiting", "checkin": "09:10"},
    },
}


@pytest.fixture
def mixed(cq):
    cq.db.write_text(json.dumps(OLD_MIXED), encoding="utf-8")
    return cq


def test_old_cancelled_time_is_free(mixed):
    assert mixed("book", "P3", MON, "09:00") == (0, ["booked A3"])


def test_old_cancelled_patient_can_book_that_day(mixed):
    assert mixed("book", "P1", MON, "10:00") == (0, ["booked A3"])


def test_old_waiting_without_level_is_level_3(mixed):
    assert mixed("queue", MON) == (0, ["1 | A2 | P2 | 3"])
    assert mixed("next", MON) == (0, ["calling A2 P2"])
    assert mixed("balance", "P2") == (0, ["80.00"])

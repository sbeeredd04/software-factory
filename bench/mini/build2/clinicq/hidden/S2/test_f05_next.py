"""F5: call the next patient in."""
import pytest

pytestmark = pytest.mark.feature("F5")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_calls_first_in_queue(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:30")
    clinic("checkin", "A1", "09:05")
    clinic("checkin", "A2", "09:01")
    assert clinic("next", MON) == (0, ["calling A2 P2"])
    assert clinic("queue", MON) == (0, ["1 | A1 | P1 | 3"])


def test_seen_in_schedule(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    clinic("next", MON)
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | seen"])


def test_empty_queue(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("next", MON) == (3, [])


def test_everyone_seen(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    assert clinic("next", MON)[0] == 0
    assert clinic("next", MON) == (3, [])


def test_bad_day(clinic):
    assert clinic("next", "2026-3-2") == (2, [])

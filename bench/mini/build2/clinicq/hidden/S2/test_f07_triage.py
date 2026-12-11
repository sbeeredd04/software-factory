"""F7: triage levels decide who goes first."""
import pytest

pytestmark = pytest.mark.feature("F7")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_urgent_goes_first(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("checkin", "A1", "08:50")
    assert clinic("checkin", "A2", "09:10", "--triage", "1") == (0, ["waiting 1"])
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 1", "2 | A1 | P1 | 3"])


def test_level_two_before_three(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("book", "P3", MON, "09:30")
    clinic("checkin", "A1", "08:50", "--triage", "3")
    clinic("checkin", "A2", "09:10", "--triage", "1")
    clinic("checkin", "A3", "09:20", "--triage", "2")
    assert clinic("queue", MON)[1] == ["1 | A2 | P2 | 1", "2 | A3 | P3 | 2", "3 | A1 | P1 | 3"]


def test_same_level_by_arrival(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("checkin", "A1", "09:00", "--triage", "2")
    clinic("checkin", "A2", "08:59", "--triage", "2")
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 2", "2 | A1 | P1 | 2"])


def test_next_calls_urgent(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("checkin", "A1", "08:50")
    clinic("checkin", "A2", "09:10", "--triage", "1")
    assert clinic("next", MON) == (0, ["calling A2 P2"])


@pytest.mark.parametrize("level", ["0", "4", "x", "1.5"])
def test_bad_level_refused(clinic, level):
    clinic("book", "P1", MON, "09:00")
    assert clinic("checkin", "A1", "08:55", "--triage", level) == (2, [])
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | booked"])

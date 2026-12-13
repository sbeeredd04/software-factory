"""F18: late arrivals lose their place."""
import pytest

pytestmark = pytest.mark.feature("F18")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_late_arrival_loses_place(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "10:00")
    assert clinic("checkin", "A1", "09:16") == (0, ["waiting 1"])
    assert clinic("checkin", "A2", "09:40") == (0, ["waiting 1"])
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P1 | 3"])


def test_fifteen_minutes_is_still_on_time(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "10:00")
    clinic("checkin", "A1", "09:15")
    clinic("checkin", "A2", "09:40")
    assert clinic("queue", MON) == (0, ["1 | A1 | P1 | 3", "2 | A2 | P2 | 3"])


def test_late_arrival_and_walk_in_by_arrival(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "09:20")
    clinic("walkin", "P2", MON, "09:10")
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P1 | 3"])


def test_triage_still_comes_first(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "10:00")
    clinic("checkin", "A1", "09:30", "--triage", "1")
    clinic("checkin", "A2", "09:40")
    assert clinic("queue", MON) == (0, ["1 | A1 | P1 | 1", "2 | A2 | P2 | 3"])


def test_late_visit_costs_the_same(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "09:45")
    assert clinic("next", MON) == (0, ["calling A1 P1"])
    assert clinic("balance", "P1") == (0, ["80.00"])

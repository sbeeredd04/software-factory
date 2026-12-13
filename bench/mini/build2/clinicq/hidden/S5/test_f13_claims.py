"""F13: the daily claims list for the insurers."""
import pytest

pytestmark = pytest.mark.feature("F13")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_claims_for_a_day(clinic):
    clinic("set-plan", "P1", "basic")
    clinic("set-plan", "P2", "plus")
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:15")
    clinic("book", "P3", MON, "09:30")
    clinic("checkin", "A1", "09:00", "--triage", "2")
    clinic("checkin", "A2", "09:10")
    clinic("checkin", "A3", "09:20")
    for _ in range(3):
        assert clinic("next", MON)[0] == 0
    assert clinic("claims", MON) == (0, ["A1 | P1 | basic | 99.87", "A2 | P2 | plus | 65.00", "total 164.87"])


def test_ordered_by_appointment_number(clinic):
    for day in ["2026-03-09", "2026-03-10", "2026-03-11", "2026-03-12", "2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18"]:
        clinic("book", "P3", day, "09:00")
    clinic("set-plan", "P1", "plus")
    clinic("set-plan", "P2", "plus")
    assert clinic("book", "P1", MON, "09:00") == (0, ["booked A9"])
    assert clinic("book", "P2", MON, "09:15") == (0, ["booked A10"])
    clinic("checkin", "A10", "08:50")
    clinic("checkin", "A9", "08:55")
    clinic("next", MON)
    clinic("next", MON)
    assert clinic("claims", MON) == (0, ["A9 | P1 | plus | 65.00", "A10 | P2 | plus | 65.00", "total 130.00"])


def test_plan_at_visit_time_counts(clinic):
    clinic("set-plan", "P1", "basic")
    visit(clinic, "P1", MON, "09:00")
    clinic("set-plan", "P1", "none")
    assert clinic("claims", MON) == (0, ["A1 | P1 | basic | 68.00", "total 68.00"])


def test_no_claims(clinic):
    visit(clinic, "P3", MON, "09:00")
    clinic("set-plan", "P1", "basic")
    clinic("book", "P1", MON, "10:00")
    assert clinic("claims", MON) == (0, ["no claims"])


def test_bad_day(clinic):
    assert clinic("claims", "yesterday") == (2, [])


def test_claims_after_july_rise(clinic):
    clinic("set-plan", "P1", "basic")
    visit(clinic, "P1", "2026-07-01", "09:00", triage="2")
    assert clinic("claims", "2026-07-01") == (0, ["A1 | P1 | basic | 94.00", "total 94.00"])


def test_insurer_pays_all_of_plus_urgent(clinic):
    clinic("set-plan", "P1", "plus")
    visit(clinic, "P1", MON, "09:00", triage="1")
    assert clinic("claims", MON) == (0, ["A1 | P1 | plus | 147.50", "total 147.50"])

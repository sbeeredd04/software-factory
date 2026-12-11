"""F17: walk-in patients."""
import pytest

pytestmark = pytest.mark.feature("F17")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_walk_in_joins_queue(clinic):
    assert clinic("walkin", "P2", MON, "09:00") == (0, ["walk-in A1, waiting 1"])
    assert clinic("queue", MON) == (0, ["1 | A1 | P2 | 3"])


def test_appointment_before_walk_in_at_same_level(clinic):
    clinic("walkin", "P2", MON, "09:00")
    clinic("book", "P1", MON, "09:30")
    assert clinic("checkin", "A2", "09:25") == (0, ["waiting 1"])
    assert clinic("queue", MON) == (0, ["1 | A2 | P1 | 3", "2 | A1 | P2 | 3"])


def test_triage_beats_appointment(clinic):
    clinic("walkin", "P2", MON, "09:00", "--triage", "2")
    clinic("book", "P1", MON, "09:30")
    clinic("checkin", "A2", "09:25")
    assert clinic("queue", MON) == (0, ["1 | A1 | P2 | 2", "2 | A2 | P1 | 3"])


def test_walk_ins_by_arrival(clinic):
    clinic("walkin", "P3", MON, "09:10")
    assert clinic("walkin", "P2", MON, "09:05") == (0, ["walk-in A2, waiting 1"])
    assert clinic("queue", MON) == (0, ["1 | A2 | P2 | 3", "2 | A1 | P3 | 3"])


def test_walk_ins_arriving_together_by_number(clinic):
    for day in ["2026-03-09", "2026-03-10", "2026-03-11", "2026-03-12", "2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18"]:
        clinic("book", "P3", day, "09:00")
    clinic("walkin", "P1", MON, "09:05")
    clinic("walkin", "P2", MON, "09:05")
    assert clinic("queue", MON) == (0, ["1 | A9 | P1 | 3", "2 | A10 | P2 | 3"])


def test_walk_in_takes_no_slot(clinic):
    clinic("walkin", "P2", MON, "09:00")
    assert clinic("book", "P3", MON, "09:00") == (0, ["booked A2"])


def test_schedule_lists_walk_in_at_arrival(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("walkin", "P2", MON, "09:00")
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | booked", "09:00 | A2 | P2 | waiting"])


def test_walk_in_fee(clinic):
    clinic("walkin", "P2", MON, "09:05", "--triage", "2")
    assert clinic("next", MON) == (0, ["calling A1 P2"])
    assert clinic("balance", "P2") == (0, ["117.50"])


@pytest.mark.parametrize(
    "pid,day,time,triage",
    [("P9", MON, "09:00", "3"), ("P1", SAT, "09:00", "3"), ("P1", MON, "9:00", "3"), ("P1", MON, "09:00", "5")],
)
def test_bad_walk_in_refused(clinic, pid, day, time, triage):
    assert clinic("walkin", pid, day, time, "--triage", triage) == (2, [])


def test_refused_with_open_appointment_that_day(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("walkin", "P1", MON, "08:30") == (2, [])
    clinic("checkin", "A1", "08:40")
    assert clinic("walkin", "P1", MON, "08:45") == (2, [])


def test_allowed_again_after_being_seen(clinic):
    clinic("walkin", "P1", MON, "09:00")
    clinic("next", MON)
    assert clinic("walkin", "P1", MON, "11:00") == (0, ["walk-in A2, waiting 1"])


def test_closed_day_refused(clinic):
    clinic("close-day", MON)
    assert clinic("walkin", "P1", MON, "09:00") == (2, [])


def test_missed_appointments_do_not_stop_walk_ins(clinic):
    for day in (MON, TUE):
        clinic("book", "P1", day, "09:00")
        clinic("close-day", day)
    assert clinic("book", "P1", WED, "09:00") == (4, [])
    assert clinic("walkin", "P1", WED, "09:00") == (0, ["walk-in A3, waiting 1"])


def test_unseen_walk_in_left_at_close(clinic):
    clinic("walkin", "P2", MON, "09:00")
    assert clinic("close-day", MON) == (0, ["closed 2026-03-02, no-shows 0"])
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P2 | left"])
    assert clinic("balance", "P2") == (0, ["0.00"])


def test_walk_in_on_basic_plan(clinic):
    clinic("set-plan", "P2", "basic")
    clinic("walkin", "P2", MON, "09:05", "--triage", "2")
    clinic("next", MON)
    assert clinic("balance", "P2") == (0, ["17.63"])


def test_walk_in_on_basic_plan_after_july_rise(clinic):
    clinic("set-plan", "P2", "basic")
    clinic("walkin", "P2", "2026-07-01", "09:05", "--triage", "2")
    clinic("next", "2026-07-01")
    assert clinic("statement", "P2") == (0, ["2026-07-01 | visit | 23.50", "balance 23.50"])


def test_walk_in_on_plus_plan_urgent(clinic):
    clinic("set-plan", "P2", "plus")
    clinic("walkin", "P2", MON, "09:05", "--triage", "1")
    clinic("next", MON)
    assert clinic("balance", "P2") == (0, ["0.00"])


def test_walk_in_in_claims_list(clinic):
    clinic("set-plan", "P1", "basic")
    clinic("set-plan", "P2", "plus")
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:55")
    clinic("walkin", "P2", MON, "09:05")
    clinic("walkin", "P3", MON, "09:06")
    for _ in range(3):
        assert clinic("next", MON)[0] == 0
    assert clinic("claims", MON) == (0, ["A1 | P1 | basic | 68.00", "A2 | P2 | plus | 65.00", "total 133.00"])

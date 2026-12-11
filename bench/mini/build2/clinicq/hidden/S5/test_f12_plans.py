"""F12: insurance plans and co-pays."""
import pytest

pytestmark = pytest.mark.feature("F12")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_set_plan(clinic):
    assert clinic("set-plan", "P1", "basic") == (0, ["plan P1 basic"])


def test_unknown_plan_or_patient(clinic):
    assert clinic("set-plan", "P1", "gold") == (2, [])
    assert clinic("set-plan", "P9", "basic") == (2, [])


@pytest.mark.parametrize(
    "plan,triage,owed",
    [
        ("none", "3", "80.00"),
        ("basic", "3", "12.00"),
        ("basic", "2", "17.63"),
        ("basic", "1", "22.13"),
        ("plus", "1", "0.00"),
        ("plus", "2", "15.00"),
        ("plus", "3", "15.00"),
    ],
)
def test_patient_share(clinic, plan, triage, owed):
    clinic("set-plan", "P1", plan)
    visit(clinic, "P1", MON, "09:00", triage=triage)
    assert clinic("balance", "P1") == (0, [owed])


def test_plan_change_applies_to_later_visits(clinic):
    clinic("set-plan", "P1", "basic")
    visit(clinic, "P1", MON, "09:00")
    clinic("set-plan", "P1", "none")
    visit(clinic, "P1", TUE, "09:00")
    assert clinic("statement", "P1") == (0, ["2026-03-02 | visit | 12.00", "2026-03-03 | visit | 80.00", "balance 92.00"])


def test_cancel_and_no_show_fees_not_covered(clinic):
    clinic("set-plan", "P1", "plus")
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "10:00")
    clinic("book", "P1", WED, "09:00")
    clinic("close-day", WED)
    assert clinic("balance", "P1") == (0, ["30.00"])


@pytest.mark.parametrize(
    "day,triage,owed",
    [("2026-06-30", "2", "17.63"), ("2026-07-01", "2", "23.50"), ("2026-07-01", "1", "29.50"), ("2026-07-02", "3", "16.00")],
)
def test_basic_share_rises_in_july(clinic, day, triage, owed):
    clinic("set-plan", "P1", "basic")
    visit(clinic, "P1", day, "09:00", triage=triage)
    assert clinic("balance", "P1") == (0, [owed])


def test_rise_follows_visit_day_not_booking_order(clinic):
    clinic("set-plan", "P1", "basic")
    visit(clinic, "P1", "2026-07-01", "09:00")
    visit(clinic, "P1", "2026-06-30", "09:00")
    assert clinic("statement", "P1") == (0, ["2026-06-30 | visit | 12.00", "2026-07-01 | visit | 16.00", "balance 28.00"])


def test_plus_urgent_visit_on_statement(clinic):
    clinic("set-plan", "P1", "plus")
    visit(clinic, "P1", MON, "09:00", triage="1")
    visit(clinic, "P1", TUE, "09:00", triage="2")
    assert clinic("statement", "P1") == (0, ["2026-03-02 | visit | 0.00", "2026-03-03 | visit | 15.00", "balance 15.00"])

"""F11: a patient statement of charges and payments."""
import pytest

pytestmark = pytest.mark.feature("F11")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_listed_by_day_not_by_entry(clinic):
    visit(clinic, "P1", WED, "09:00")
    clinic("book", "P1", MON, "09:00")
    clinic("close-day", MON)
    clinic("pay", "P1", "20", TUE)
    assert clinic("statement", "P1") == (
        0,
        ["2026-03-02 | no-show | 25.00", "2026-03-03 | payment | -20.00", "2026-03-04 | visit | 80.00", "balance 85.00"],
    )


def test_same_day_in_order_recorded(clinic):
    visit(clinic, "P1", MON, "09:00")
    clinic("pay", "P1", "80", MON)
    assert clinic("statement", "P1") == (0, ["2026-03-02 | visit | 80.00", "2026-03-02 | payment | -80.00", "balance 0.00"])


def test_late_cancel_listed_on_cancel_day(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "10:00")
    assert clinic("statement", "P1") == (0, ["2026-03-02 | late-cancel | 30.00", "balance 30.00"])


def test_empty_statement(clinic):
    assert clinic("statement", "P1") == (0, ["balance 0.00"])


def test_unknown_patient(clinic):
    assert clinic("statement", "P9") == (2, [])

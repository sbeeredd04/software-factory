"""F10: patients pay what they owe."""
import pytest

pytestmark = pytest.mark.feature("F10")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_pay_in_parts(clinic):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("pay", "P1", "30", MON) == (0, ["balance 50.00"])
    assert clinic("pay", "P1", "50.00", TUE) == (0, ["balance 0.00"])
    assert clinic("balance", "P1") == (0, ["0.00"])


def test_pay_one_decimal(clinic):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("pay", "P1", "0.5", MON) == (0, ["balance 79.50"])


def test_overpay_refused(clinic):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("pay", "P1", "80.01", MON) == (2, [])
    assert clinic("balance", "P1") == (0, ["80.00"])


@pytest.mark.parametrize("amount", ["0", "0.00", "-5", "1.234", "abc", "", "1."])
def test_bad_amount_refused(clinic, amount):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("pay", "P1", amount, MON) == (2, [])


def test_nothing_owed(clinic):
    assert clinic("pay", "P1", "1", MON) == (2, [])


def test_unknown_patient_or_bad_day(clinic):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("pay", "P9", "1", MON) == (2, [])
    assert clinic("pay", "P1", "1", "2026-02-30") == (2, [])

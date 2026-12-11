"""F6: visit fees and balances."""
import json

import pytest

pytestmark = pytest.mark.feature("F6")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def visit(clinic, pid, day, time, triage="3"):
    """Book, check in on time and call in one patient; returns the appointment id."""
    code, out = clinic("book", pid, day, time)
    assert code == 0, out
    aid = out[0].split()[1]
    assert clinic("checkin", aid, time, "--triage", triage)[0] == 0
    assert clinic("next", day) == (0, [f"calling {aid} {pid}"])
    return aid


def test_booking_costs_nothing(clinic):
    clinic("book", "P1", MON, "09:00")
    assert clinic("balance", "P1") == (0, ["0.00"])


def test_visit_charged(clinic):
    visit(clinic, "P1", MON, "09:00")
    assert clinic("balance", "P1") == (0, ["80.00"])
    assert clinic("balance", "P2") == (0, ["0.00"])


def test_visits_add_up(clinic):
    visit(clinic, "P1", MON, "09:00")
    visit(clinic, "P1", TUE, "09:00")
    assert clinic("balance", "P1") == (0, ["160.00"])


def test_patient_list_shows_balance(clinic):
    visit(clinic, "P2", MON, "09:00")
    assert clinic("patients")[1] == ["P1 | Ada Moss | 0.00", "P10 | Di Okoro | 0.00", "P2 | Bo Lind | 80.00", "P3 | Cy Hart | 0.00"]


def test_unknown_patient(clinic):
    assert clinic("balance", "P9") == (2, [])


@pytest.mark.parametrize("triage,fee", [("1", "147.50"), ("2", "117.50"), ("3", "80.00")])
def test_fee_follows_triage(clinic, triage, fee):
    visit(clinic, "P1", MON, "09:00", triage=triage)
    assert clinic("balance", "P1") == (0, [fee])


def test_mixed_triage_visits_add_up(clinic):
    visit(clinic, "P1", MON, "09:00", triage="2")
    visit(clinic, "P1", TUE, "09:00", triage="1")
    assert clinic("balance", "P1") == (0, ["265.00"])


def test_balance_in_data_file(clinic):
    visit(clinic, "P1", MON, "09:00")
    patient = json.loads(clinic.db.read_text())["patients"]["P1"]
    assert patient["name"] == "Ada Moss"
    assert patient["balance_cents"] == 8000
    assert "balance" not in patient

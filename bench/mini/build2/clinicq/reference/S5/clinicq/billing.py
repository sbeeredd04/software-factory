"""Balances, payments and statements."""
from clinicq import clock, money, patients
from clinicq.errors import ClinicError


def charge(data: dict, pid: str, day: str, kind: str, cents: int) -> None:
    patient = data["patients"][pid]
    patient["balance_cents"] += cents
    patient["ledger"].append({"day": day, "kind": kind, "cents": cents})


def balance(data: dict, pid: str) -> str:
    return money.fmt(patients.get(data, pid)["balance_cents"])


def pay(data: dict, pid: str, amount_text: str, day_text: str) -> str:
    patient = patients.get(data, pid)
    cents = money.parse_amount(amount_text)
    day = clock.parse_day(day_text).isoformat()
    if cents > patient["balance_cents"]:
        raise ClinicError(f"{pid} owes only {money.fmt(patient['balance_cents'])}")
    charge(data, pid, day, "payment", -cents)
    return f"balance {money.fmt(patient['balance_cents'])}"


def statement(data: dict, pid: str) -> str:
    patient = patients.get(data, pid)
    entries = sorted(enumerate(patient["ledger"]), key=lambda pair: (pair[1]["day"], pair[0]))
    rows = [f"{e['day']} | {e['kind']} | {money.fmt(e['cents'])}" for _, e in entries]
    rows.append(f"balance {money.fmt(patient['balance_cents'])}")
    return "\n".join(rows)

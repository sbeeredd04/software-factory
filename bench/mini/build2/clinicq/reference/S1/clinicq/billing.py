"""Balances."""
from clinicq import money, patients


def charge(data: dict, pid: str, day: str, kind: str, cents: int) -> None:
    patient = data["patients"][pid]
    patient["balance_cents"] += cents


def balance(data: dict, pid: str) -> str:
    return money.fmt(patients.get(data, pid)["balance_cents"])

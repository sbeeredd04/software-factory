"""Load and save the clinic data file. Writes format version 2, reads version 1 too."""
import json
from pathlib import Path

from clinicq import money

VERSION = 2


def _patient(record: dict) -> dict:
    patient = dict(record)
    if "balance_cents" not in patient:
        patient["balance_cents"] = money.parse_stored(patient.get("balance", "0.00"))
    patient.pop("balance", None)
    patient.setdefault("ledger", [])
    patient.setdefault("plan", "none")
    return patient


def _appointment(record: dict) -> dict:
    appointment = dict(record)
    appointment.setdefault("checkin", None)
    appointment.setdefault("triage", 3)
    appointment.setdefault("minutes", 15)
    return appointment


def load(path: str) -> dict:
    file = Path(path)
    raw = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    data = {
        "patients": {pid: _patient(rec) for pid, rec in raw.get("patients", {}).items()},
        "appointments": {aid: _appointment(rec) for aid, rec in raw.get("appointments", {}).items()},
    }
    data["closed_days"] = list(raw.get("closed_days", []))
    return data


def save(path: str, data: dict) -> None:
    patients = {}
    for pid, patient in data["patients"].items():
        record = dict(patient)
        patients[pid] = record
    out = {"version": VERSION, "patients": patients, "appointments": data["appointments"]}
    out["closed_days"] = data["closed_days"]
    Path(path).write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")

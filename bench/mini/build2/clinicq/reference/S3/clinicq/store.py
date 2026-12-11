"""Load and save the clinic data file."""
import json
from pathlib import Path

from clinicq import money


def _patient(record: dict) -> dict:
    patient = dict(record)
    patient["balance_cents"] = money.parse_stored(patient.pop("balance", "0.00"))
    patient.setdefault("ledger", [])
    patient.setdefault("plan", "none")
    return patient


def _appointment(record: dict) -> dict:
    appointment = dict(record)
    appointment.setdefault("checkin", None)
    appointment.setdefault("triage", 3)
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
        record["balance"] = money.fmt(record.pop("balance_cents"))
        patients[pid] = record
    out = {"patients": patients, "appointments": data["appointments"]}
    out["closed_days"] = data["closed_days"]
    Path(path).write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")

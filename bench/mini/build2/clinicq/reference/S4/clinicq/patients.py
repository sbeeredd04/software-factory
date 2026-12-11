"""Register and list patients."""
from clinicq import money
from clinicq.errors import ClinicError


def get(data: dict, pid: str) -> dict:
    if pid not in data["patients"]:
        raise ClinicError(f"unknown patient {pid}")
    return data["patients"][pid]


def add_patient(data: dict, pid: str, name: str) -> str:
    if not pid.strip() or not name.strip():
        raise ClinicError("id and name must not be blank")
    if pid in data["patients"]:
        raise ClinicError(f"patient {pid} already exists")
    data["patients"][pid] = {"name": name, "balance_cents": 0, "ledger": [], "plan": "none"}
    return f"registered {pid}"


def list_patients(data: dict) -> str:
    rows = [
        f"{pid} | {data['patients'][pid]['name']} | {money.fmt(data['patients'][pid]['balance_cents'])}"
        for pid in sorted(data["patients"])
    ]
    return "\n".join(rows) if rows else "no patients"

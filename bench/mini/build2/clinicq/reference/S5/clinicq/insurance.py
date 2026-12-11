"""Insurance plans and the insurer's share of each day's visits."""
from clinicq import clock, money, patients
from clinicq.booking import number
from clinicq.errors import ClinicError

PLANS = ("none", "basic", "plus")


def set_plan(data: dict, pid: str, plan: str) -> str:
    patient = patients.get(data, pid)
    if plan not in PLANS:
        raise ClinicError(f"unknown plan {plan}")
    patient["plan"] = plan
    return f"plan {pid} {plan}"


def claims(data: dict, day_text: str) -> str:
    day = clock.parse_day(day_text).isoformat()
    ids = [
        aid
        for aid, appt in data["appointments"].items()
        if appt["day"] == day and appt["status"] == "seen" and appt.get("plan", "none") != "none"
    ]
    rows, total = [], 0
    for aid in sorted(ids, key=number):
        appt = data["appointments"][aid]
        rows.append(f"{aid} | {appt['patient']} | {appt['plan']} | {money.fmt(appt['insurer'])}")
        total += appt["insurer"]
    if not rows:
        return "no claims"
    rows.append(f"total {money.fmt(total)}")
    return "\n".join(rows)

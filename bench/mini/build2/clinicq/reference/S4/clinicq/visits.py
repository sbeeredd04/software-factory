"""Call the next patient in and charge the visit."""
from clinicq import billing, clock, queue, closing, fees
from clinicq.errors import ClinicError


def call_next(data: dict, day_text: str) -> str:
    day = clock.parse_day(day_text).isoformat()
    if closing.is_closed(data, day):
        raise ClinicError(f"{day} is closed")
    ids = queue.waiting(data, day)
    if not ids:
        raise ClinicError("no one is waiting", 3)
    aid = ids[0]
    appt = data["appointments"][aid]
    appt["status"] = "seen"
    plan = data["patients"][appt["patient"]]["plan"]
    fee = fees.visit_fee(appt)
    copay = fees.copay(plan, fee, appt)
    appt.update(fee=fee, plan=plan, insurer=fee - copay)
    billing.charge(data, appt["patient"], day, "visit", copay)
    return f"calling {aid} {appt['patient']}"

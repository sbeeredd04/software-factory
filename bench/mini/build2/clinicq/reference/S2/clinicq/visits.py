"""Call the next patient in and charge the visit."""
from clinicq import billing, clock, queue, closing
from clinicq.errors import ClinicError

VISIT_FEE = 8000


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
    billing.charge(data, appt["patient"], day, "visit", VISIT_FEE)
    return f"calling {aid} {appt['patient']}"

"""Close a day: booked patients who never came are no-shows."""
from datetime import date

from clinicq import billing, clock, history
from clinicq.errors import ClinicError


def is_closed(data: dict, day: str) -> bool:
    return day in data["closed_days"]


def penalty(data: dict, pid: str, day: date) -> int:
    return 2500 if history.no_shows_before(data, pid, day) == 0 else 5000


def close_day(data: dict, day_text: str) -> str:
    day = clock.parse_day(day_text)
    iso = day.isoformat()
    if is_closed(data, iso):
        raise ClinicError(f"{iso} is already closed")
    missed = 0
    ids = [aid for aid, appt in data["appointments"].items() if appt["day"] == iso]
    for aid in sorted(ids, key=lambda aid: int(aid[1:])):
        appt = data["appointments"][aid]
        if appt["status"] == "booked":
            billing.charge(data, appt["patient"], iso, "no-show", penalty(data, appt["patient"], day))
            appt["status"] = "no-show"
            missed += 1
        elif appt["status"] == "waiting":
            appt["status"] = "left"
    data["closed_days"].append(iso)
    return f"closed {iso}, no-shows {missed}"

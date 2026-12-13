"""Check a patient in when they arrive."""
from clinicq import clock, queue
from clinicq.errors import ClinicError

TRIAGE_LEVELS = ("1", "2", "3")


def parse_triage(text: str) -> int:
    if text not in TRIAGE_LEVELS:
        raise ClinicError(f"triage must be 1, 2 or 3, not {text}")
    return int(text)

LATE_AFTER = 15


def check_in(data: dict, aid: str, time_text: str, triage_text: str = "3") -> str:
    if aid not in data["appointments"]:
        raise ClinicError(f"unknown appointment {aid}")
    appt = data["appointments"][aid]
    arrived = clock.parse_time(time_text)
    triage = parse_triage(triage_text)
    if appt["status"] != "booked":
        raise ClinicError(f"{aid} is {appt['status']}, not booked")
    appt["status"] = "waiting"
    appt["checkin"] = clock.fmt_time(arrived)
    appt["triage"] = triage
    appt["late"] = arrived > clock.parse_time(appt["time"]) + LATE_AFTER
    return f"waiting {queue.position(data, aid)}"

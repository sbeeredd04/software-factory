"""Check a patient in when they arrive."""
from clinicq import clock, queue
from clinicq.errors import ClinicError


def check_in(data: dict, aid: str, time_text: str) -> str:
    if aid not in data["appointments"]:
        raise ClinicError(f"unknown appointment {aid}")
    appt = data["appointments"][aid]
    arrived = clock.parse_time(time_text)
    if appt["status"] != "booked":
        raise ClinicError(f"{aid} is {appt['status']}, not booked")
    appt["status"] = "waiting"
    appt["checkin"] = clock.fmt_time(arrived)
    return f"waiting {queue.position(data, aid)}"

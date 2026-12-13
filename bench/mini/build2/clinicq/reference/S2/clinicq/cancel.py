"""Cancel a booked appointment; late cancels cost a fee."""
from datetime import timedelta

from clinicq import billing, clock
from clinicq.errors import ClinicError

LATE_FEE = 3000
NOTICE = timedelta(hours=24)


def cancel(data: dict, aid: str, day_text: str, time_text: str) -> str:
    if aid not in data["appointments"]:
        raise ClinicError(f"unknown appointment {aid}")
    appt = data["appointments"][aid]
    day = clock.parse_day(day_text).isoformat()
    when = clock.moment(day, clock.fmt_time(clock.parse_time(time_text)))
    if appt["status"] != "booked":
        raise ClinicError(f"{aid} is {appt['status']}, not booked")
    start = clock.moment(appt["day"], appt["time"])
    if when >= start:
        raise ClinicError(f"{aid} has already started")
    appt["status"] = "cancelled"
    if start - when < NOTICE:
        billing.charge(data, appt["patient"], day, "late-cancel", LATE_FEE)
        return "cancelled, fee 30.00"
    return "cancelled"

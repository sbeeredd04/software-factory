"""Book appointments and show a day's schedule."""
from clinicq import clock, patients, closing, history
from clinicq.errors import ClinicError

OPENS = 8 * 60
CLOSES = 17 * 60
SLOT = 15


def number(aid: str) -> int:
    return int(aid[1:])


def next_id(data: dict) -> str:
    return f"A{len(data['appointments']) + 1}"


def _overlaps(data: dict, day: str, start: int, minutes: int) -> bool:
    for appt in data["appointments"].values():
        if appt["day"] != day or appt["status"] == "cancelled" or appt.get("walkin"):
            continue
        other = clock.parse_time(appt["time"])
        if start < other + appt.get("minutes", SLOT) and other < start + minutes:
            return True
    return False


def book(data: dict, pid: str, day_text: str, time_text: str, long: bool = False) -> str:
    patients.get(data, pid)
    day = clock.parse_day(day_text)
    start = clock.parse_time(time_text)
    minutes = 2 * SLOT if long else SLOT
    if not clock.is_weekday(day):
        raise ClinicError("the clinic is closed at weekends")
    if start % SLOT or start < OPENS or start + minutes > CLOSES:
        raise ClinicError(f"cannot book at {time_text}")
    iso = day.isoformat()
    if closing.is_closed(data, iso):
        raise ClinicError(f"{iso} is closed")
    for appt in data["appointments"].values():
        if appt["patient"] == pid and appt["day"] == iso and appt["status"] != "cancelled":
            raise ClinicError(f"{pid} already has an appointment on {iso}")
    if history.no_shows_before(data, pid, day) >= 2:
        raise ClinicError(f"{pid} missed too many appointments", 4)
    if _overlaps(data, iso, start, minutes):
        raise ClinicError("that time is taken", 3)
    aid = next_id(data)
    data["appointments"][aid] = {
        "patient": pid,
        "day": iso,
        "time": clock.fmt_time(start),
        "status": "booked",
        "checkin": None,
        "triage": 3,
        "minutes": minutes,
    }
    return f"booked {aid}"


def schedule(data: dict, day_text: str) -> str:
    day = clock.parse_day(day_text).isoformat()
    ids = [aid for aid, appt in data["appointments"].items() if appt["day"] == day and appt["status"] != "cancelled"]
    ids.sort(key=lambda aid: (data["appointments"][aid]["time"], number(aid)))
    rows = []
    for aid in ids:
        appt = data["appointments"][aid]
        rows.append(f"{appt['time']} | {aid} | {appt['patient']} | {appt['status']}")
    return "\n".join(rows) if rows else "no appointments"

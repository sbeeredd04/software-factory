"""Walk-ins: patients who arrive without an appointment."""
from clinicq import clock, closing, patients, queue
from clinicq.booking import next_id
from clinicq.checkin import parse_triage
from clinicq.errors import ClinicError


def walk_in(data: dict, pid: str, day_text: str, time_text: str, triage_text: str = "3") -> str:
    patients.get(data, pid)
    day = clock.parse_day(day_text)
    arrived = clock.fmt_time(clock.parse_time(time_text))
    triage = parse_triage(triage_text)
    iso = day.isoformat()
    if not clock.is_weekday(day):
        raise ClinicError("the clinic is closed at weekends")
    if closing.is_closed(data, iso):
        raise ClinicError(f"{iso} is closed")
    for appt in data["appointments"].values():
        if appt["patient"] == pid and appt["day"] == iso and appt["status"] in ("booked", "waiting"):
            raise ClinicError(f"{pid} already has an open appointment on {iso}")
    aid = next_id(data)
    data["appointments"][aid] = {
        "patient": pid,
        "day": iso,
        "time": arrived,
        "status": "waiting",
        "checkin": arrived,
        "triage": triage,
        "minutes": 15,
        "walkin": True,
        "late": False,
    }
    return f"walk-in {aid}, waiting {queue.position(data, aid)}"

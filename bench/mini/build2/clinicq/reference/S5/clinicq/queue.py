"""The waiting room queue: who is seen next."""
from clinicq import clock
from clinicq.booking import number


def _key(aid: str, appt: dict) -> tuple:
    return (
        appt["triage"],
        1 if appt.get("walkin") or appt.get("late") else 0,
        appt["checkin"],
        appt["time"],
        number(aid),
    )


def waiting(data: dict, day: str) -> list[str]:
    ids = [aid for aid, appt in data["appointments"].items() if appt["day"] == day and appt["status"] == "waiting"]
    return sorted(ids, key=lambda aid: _key(aid, data["appointments"][aid]))


def position(data: dict, aid: str) -> int:
    return waiting(data, data["appointments"][aid]["day"]).index(aid) + 1


def show(data: dict, day_text: str) -> str:
    day = clock.parse_day(day_text).isoformat()
    rows = []
    for pos, aid in enumerate(waiting(data, day), start=1):
        appt = data["appointments"][aid]
        rows.append(f"{pos} | {aid} | {appt['patient']} | {appt['triage']}")
    return "\n".join(rows) if rows else "no one waiting"

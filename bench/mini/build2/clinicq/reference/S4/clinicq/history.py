"""A patient's no-show history."""
from datetime import date

WINDOW_DAYS = 90


def no_shows_before(data: dict, pid: str, day: date) -> int:
    """No-shows on earlier days fewer than 90 days before the given day."""
    count = 0
    for appt in data["appointments"].values():
        if appt["patient"] != pid or appt["status"] != "no-show":
            continue
        if 1 <= (day - date.fromisoformat(appt["day"])).days < WINDOW_DAYS:
            count += 1
    return count

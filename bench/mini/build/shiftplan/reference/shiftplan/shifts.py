"""Shifts and their times (F2)."""
import re
from datetime import date, datetime

TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def parse_day(text) -> date:
    if not isinstance(text, str):
        raise ValueError("day must be YYYY-MM-DD")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"bad day {text!r}") from None


def minutes(text) -> int:
    match = TIME.match(text) if isinstance(text, str) else None
    if not match:
        raise ValueError(f"bad time {text!r}")
    return int(match.group(1)) * 60 + int(match.group(2))


def add_shift(planner, shift_id, day, start, end, role=None, needed=1) -> None:
    if not isinstance(shift_id, str) or not shift_id.strip():
        raise ValueError("shift id must be non-blank text")
    if shift_id in planner._shifts:
        raise ValueError(f"shift {shift_id} already exists")
    parse_day(day)
    if minutes(end) <= minutes(start):
        raise ValueError("a shift must end after it starts")
    if role is not None and (not isinstance(role, str) or not role.strip()):
        raise ValueError("role must be non-blank text or None")
    if isinstance(needed, bool) or not isinstance(needed, int) or needed < 1:
        raise ValueError("needed must be a whole number of at least 1")
    planner._shifts[shift_id] = {"id": shift_id, "day": day, "start": start, "end": end,
                                 "role": role, "needed": needed}
    planner._assignments[shift_id] = []


def get(planner, shift_id) -> dict:
    if shift_id not in planner._shifts:
        raise KeyError(shift_id)
    return planner._shifts[shift_id]


def hours(shift) -> float:
    return (minutes(shift["end"]) - minutes(shift["start"])) / 60


def bounds(shift) -> tuple:
    day = parse_day(shift["day"])
    start, end = minutes(shift["start"]), minutes(shift["end"])
    return (datetime(day.year, day.month, day.day, start // 60, start % 60),
            datetime(day.year, day.month, day.day, end // 60, end % 60))


def order_key(shift) -> tuple:
    return (shift["day"], shift["start"], shift["id"])


def shift(planner, shift_id) -> dict:
    found = get(planner, shift_id)
    return {**found, "hours": hours(found)}


def shifts(planner) -> list:
    return [s["id"] for s in sorted(planner._shifts.values(), key=order_key)]

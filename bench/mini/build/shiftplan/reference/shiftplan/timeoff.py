"""Time off (F7)."""
from shiftplan import assigning, roster, shifts


def set_unavailable(planner, name, day) -> None:
    roster.get(planner, name)
    shifts.parse_day(day)
    if any(s["day"] == day for s in assigning.shifts_of(planner, name)):
        raise ValueError(f"{name} already works on {day}")
    planner._time_off[name].add(day)


def check(planner, shift, name):
    if shift["day"] in planner._time_off.get(name, set()):
        return "unavailable"
    return None

"""Weekly hours (F6)."""
from shiftplan import assigning, shifts


def week_of(shift) -> tuple:
    return tuple(shifts.parse_day(shift["day"]).isocalendar())[:2]


def week_hours(planner, name, week) -> float:
    return sum(shifts.hours(s) for s in assigning.shifts_of(planner, name) if week_of(s) == week)


def check(planner, shift, name):
    total = week_hours(planner, name, week_of(shift)) + shifts.hours(shift)
    if total > planner._people[name]["max_hours"] + 1e-9:
        return "hours"
    return None

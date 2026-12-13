"""Rest between days (F10)."""
from datetime import timedelta

from shiftplan import assigning, shifts

MIN_REST = timedelta(hours=11)


def check(planner, shift, name):
    start, end = shifts.bounds(shift)
    for other in assigning.shifts_of(planner, name):
        if other["day"] == shift["day"]:
            continue
        other_start, other_end = shifts.bounds(other)
        gap = start - other_end if other_end <= start else other_start - end
        if gap < MIN_REST:
            return "rest"
    return None

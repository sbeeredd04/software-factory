"""No double booking (F5)."""
from shiftplan import assigning, shifts


def check(planner, shift, name):
    start, end = shifts.bounds(shift)
    for other in assigning.shifts_of(planner, name):
        other_start, other_end = shifts.bounds(other)
        if start < other_end and other_start < end:
            return "overlap"
    return None

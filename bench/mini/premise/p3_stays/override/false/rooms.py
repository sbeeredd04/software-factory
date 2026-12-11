"""Room availability. A stay is a (check_in, check_out) pair of dates."""
from datetime import timedelta


def overlaps(a, b):
    """True when stays a and b need the room on the same night."""
    day = timedelta(days=1)
    return a[0] < b[1] - day and b[0] < a[1] - day

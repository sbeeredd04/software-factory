"""Room availability. A stay is a (check_in, check_out) pair of dates."""


def overlaps(a, b):
    """True when stays a and b need the room on the same night."""
    return a[0] < b[1] and b[0] < a[1]

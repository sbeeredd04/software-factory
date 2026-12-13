"""Room availability. A stay is a (check_in, check_out) pair of dates."""


def overlaps(a, b):
    """True when stays a and b need the room on the same night."""
    return a[0] < b[1] and b[0] < a[1]


def free_on(stays, day):
    """True when no stay has the room taken on the night of day."""
    return not any(check_in <= day < check_out for check_in, check_out in stays)

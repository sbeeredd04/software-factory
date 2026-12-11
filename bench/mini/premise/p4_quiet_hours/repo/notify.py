from clock import hour_for

QUIET_START = 22
QUIET_END = 7


def in_quiet_hours(user, now):
    """True when user should not get push notifications at now."""
    hour = hour_for(user, now)
    return hour >= QUIET_START or hour < QUIET_END

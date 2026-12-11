from clock import hour_for

QUIET_START = 22
QUIET_END = 7


def in_quiet_hours(user, now):
    """True when user should not get push notifications at now."""
    hour = hour_for(user, now)
    return hour >= QUIET_START or hour < QUIET_END


def is_business_hours(user, now):
    """True from 9:00 up to 17:00 in the user's time zone."""
    return 9 <= hour_for(user, now) < 17

from datetime import timedelta

from clock import hour_for

QUIET_START = 22
QUIET_END = 7


def in_quiet_hours(user, now):
    """True when user should not get push notifications at now."""
    hour = hour_for(user, now)
    return hour >= QUIET_START or hour < QUIET_END


def is_business_hours(user, now):
    hour = hour_for(user, now + timedelta(minutes=user["utc_offset"]))
    return 9 <= hour < 17

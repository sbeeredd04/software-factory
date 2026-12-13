from datetime import timedelta


def hour_for(user, now):
    """The hour of day for user at now, an aware UTC datetime."""
    return (now + timedelta(minutes=user["utc_offset"])).hour

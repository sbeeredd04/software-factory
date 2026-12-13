from timeutil import parse_ts, utc_now


def is_expired(expires_at, now=None):
    now = now or utc_now()
    return parse_ts(expires_at) <= now


def seconds_until(expires_at, now):
    return int((parse_ts(expires_at) - now).total_seconds())

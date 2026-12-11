"""Time helpers. Everything here works with naive UTC datetimes."""
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_ts(text):
    """Parse an ISO 8601 timestamp into a naive UTC datetime."""
    value = datetime.fromisoformat(text)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value

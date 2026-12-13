"""Time helpers. Everything here works with timezone-aware UTC datetimes."""
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_ts(text):
    """Parse an ISO 8601 timestamp. Naive input is read as UTC; the result is always aware UTC."""
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)

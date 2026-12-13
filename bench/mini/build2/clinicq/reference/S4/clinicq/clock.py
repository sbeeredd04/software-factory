"""Days (YYYY-MM-DD) and times of day (HH:MM, 24 hour clock)."""
import re
from datetime import date, datetime

from clinicq.errors import ClinicError

_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_TIME = re.compile(r"\d{2}:\d{2}")


def parse_day(text: str) -> date:
    if not _DAY.fullmatch(text):
        raise ClinicError(f"not a day: {text}")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ClinicError(f"not a day: {text}") from None


def parse_time(text: str) -> int:
    """Minutes after midnight."""
    if not _TIME.fullmatch(text):
        raise ClinicError(f"not a time: {text}")
    hours, minutes = int(text[:2]), int(text[3:])
    if hours > 23 or minutes > 59:
        raise ClinicError(f"not a time: {text}")
    return hours * 60 + minutes


def fmt_time(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def is_weekday(day: date) -> bool:
    return day.weekday() < 5


def moment(day: str, time: str) -> datetime:
    return datetime.fromisoformat(f"{day}T{time}")

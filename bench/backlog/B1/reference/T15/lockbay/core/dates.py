"""Calendar helpers. Days are ISO strings (YYYY-MM-DD) at the edges and date objects inside.

A billing period is a calendar month written YYYY-MM. Day counts are whole days; "N days after
D" is D plus N calendar days.
"""
from __future__ import annotations

import calendar
import datetime as dt
import re

from lockbay.core.errors import BadInput

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH = re.compile(r"^(\d{4})-(\d{2})$")


def parse_day(text: str) -> dt.date:
    """Parse YYYY-MM-DD strictly; impossible days such as 2026-02-30 are refused."""
    if text is None or not _DAY.match(text.strip()):
        raise BadInput(f"bad day: {text!r}")
    try:
        return dt.date.fromisoformat(text.strip())
    except ValueError as exc:
        raise BadInput(f"bad day: {text!r}") from exc


def parse_month(text: str) -> tuple[int, int]:
    """Parse YYYY-MM into (year, month)."""
    match = _MONTH.match((text or "").strip())
    if not match:
        raise BadInput(f"bad month: {text!r}")
    year, month = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12 or year < 1900:
        raise BadInput(f"bad month: {text!r}")
    return year, month


def month_key(day: dt.date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def first_of(year: int, month: int) -> dt.date:
    return dt.date(year, month, 1)


def first_of_month(day: dt.date) -> dt.date:
    return day.replace(day=1)


def days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def last_of_month(day: dt.date) -> dt.date:
    return day.replace(day=days_in_month(day.year, day.month))


def next_month(year: int, month: int) -> tuple[int, int]:
    return (year + 1, 1) if month == 12 else (year, month + 1)


def prev_month(year: int, month: int) -> tuple[int, int]:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def first_of_next_month(day: dt.date) -> dt.date:
    year, month = next_month(day.year, day.month)
    return dt.date(year, month, 1)


def first_on_or_after(day: dt.date) -> dt.date:
    """day itself when it is the 1st of a month, otherwise the 1st of the next month."""
    return day if day.day == 1 else first_of_next_month(day)


def add_days(day: dt.date, days: int) -> dt.date:
    return day + dt.timedelta(days=days)


def days_between(earlier: dt.date, later: dt.date) -> int:
    """later minus earlier in whole days (negative when later is before earlier)."""
    return (later - earlier).days


def add_months(day: dt.date, months: int) -> dt.date:
    """Same day of month, months later; clamped to the month's last day."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    return dt.date(year, month, min(day.day, days_in_month(year, month)))


def remaining_days_in_month(day: dt.date) -> int:
    """Days from day to the month's end, counting day itself."""
    return days_in_month(day.year, day.month) - day.day + 1


def iso(day: dt.date | None) -> str | None:
    return day.isoformat() if day else None


def from_iso(text: str | None) -> dt.date | None:
    return dt.date.fromisoformat(text) if text else None


def months_between(start: tuple[int, int], end: tuple[int, int]) -> list[str]:
    """Month keys from start to end inclusive."""
    out = []
    year, month = start
    while (year, month) <= end:
        out.append(f"{year:04d}-{month:02d}")
        year, month = next_month(year, month)
    return out


def today() -> dt.date:
    """The current day; commands accept --on to fix the day explicitly."""
    return dt.date.today()

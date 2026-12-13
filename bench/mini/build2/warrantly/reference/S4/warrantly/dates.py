"""Day parsing and the month arithmetic behind coverage windows."""
import calendar
import re
from datetime import date, timedelta

from warrantly.errors import WarrantlyError

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_day(text: str | None) -> date:
    """A YYYY-MM-DD day; None means today."""
    if text is None:
        return date.today()
    if not _DAY.match(text):
        raise WarrantlyError(f"bad day: {text}")
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise WarrantlyError(f"bad day: {text}") from exc


def end_after(start: date, months: int) -> date:
    """Last covered day of a window of whole months starting on start.

    The window ends the day before the same date months later; when that month has no such
    date, it ends on the last day of that month.
    """
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    if start.day > last:
        return date(year, month, last)
    return date(year, month, start.day) - timedelta(days=1)

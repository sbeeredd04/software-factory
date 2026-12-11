"""Days the shop is open for pickups."""

from datetime import date

CLOSED_WEEKDAYS = frozenset({0})
CLOSED_DATES = frozenset({date(2027, 12, 25), date(2027, 12, 26), date(2028, 1, 1)})


def is_open(day: date) -> bool:
    """The shop is closed on Mondays and on the dates in CLOSED_DATES."""
    return day.weekday() not in CLOSED_WEEKDAYS and day not in CLOSED_DATES

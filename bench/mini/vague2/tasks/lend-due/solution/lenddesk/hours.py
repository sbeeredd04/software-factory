"""Opening days and hours of the lending desk."""

from datetime import date, time, timedelta

DAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

HOURS = {
    "mon": (time(9, 0), time(18, 0)),
    "tue": (time(9, 0), time(18, 0)),
    "wed": (time(9, 0), time(20, 0)),
    "thu": (time(9, 0), time(18, 0)),
    "fri": (time(9, 0), time(17, 0)),
    "sat": (time(10, 0), time(13, 0)),
}

CLOSED_DATES = frozenset({
    date(2027, 3, 29),
    date(2027, 12, 24),
    date(2027, 12, 25),
    date(2027, 12, 27),
    date(2028, 1, 1),
})


def is_open(day: date) -> bool:
    """True when the desk opens at all on day."""
    return DAY_NAMES[day.weekday()] in HOURS and day not in CLOSED_DATES


def opening_hours(day: date):
    """(opens, closes) for day, or None when the desk is closed."""
    if not is_open(day):
        return None
    return HOURS[DAY_NAMES[day.weekday()]]


def describe(day: date) -> str:
    """One line for the hours command, for example 'Sat 06 Mar 2027 10:00-13:00'."""
    hours = opening_hours(day)
    if hours is None:
        return f"{day:%a %d %b %Y} closed"
    opens, closes = hours
    return f"{day:%a %d %b %Y} {opens:%H:%M}-{closes:%H:%M}"


def next_open_day(day: date) -> date:
    """day itself when the desk is open, otherwise the first open day after it."""
    while not is_open(day):
        day += timedelta(days=1)
    return day

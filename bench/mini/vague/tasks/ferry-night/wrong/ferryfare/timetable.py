"""Sailing timetable and next-departure lookup."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

DAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

DEFAULT_TIMETABLE = """
# days    from  dep    to   arr
mon-sat   HAV   06:40  TAR  07:25
mon-sat   HAV   09:10  GUL  09:40
mon-sat   HAV   17:30  TAR  18:15
mon-sat   HAV   22:50  OSP  00:35
sun       HAV   10:00  TAR  10:45
sun       HAV   16:00  GUL  16:30
daily     TAR   07:40  HAV  08:25
daily     TAR   18:30  HAV  19:15
mon-fri   GUL   08:00  HAV  08:30
sun       BRI   12:00  HAV  13:30
"""

MAX_DAYS_AHEAD = 7

CLOSED_DATES = frozenset({date(2027, 1, 1), date(2027, 12, 25), date(2028, 1, 1)})


@dataclass(frozen=True)
class Sailing:
    days: frozenset
    origin: str
    depart: time
    dest: str
    arrive: time


@dataclass(frozen=True)
class Departure:
    origin: str
    dest: str
    depart: datetime
    arrive: datetime


def parse_days(spec: str) -> frozenset:
    """'mon-sat', 'sun', 'mon,wed' or 'daily' as a set of weekday numbers (mon = 0)."""
    spec = spec.strip().lower()
    if spec == "daily":
        return frozenset(range(7))
    days = set()
    for part in spec.split(","):
        if "-" in part:
            first, last = (DAY_NAMES.index(name) for name in part.split("-", 1))
            days.update(range(first, last + 1))
        else:
            days.add(DAY_NAMES.index(part))
    return frozenset(days)


def _clock(text: str) -> time:
    hours, minutes = text.split(":")
    return time(int(hours), int(minutes))


def parse_timetable(text: str) -> list:
    """Parse timetable text into Sailing records. Blank lines and # comments are skipped."""
    sailings = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        days, origin, depart, dest, arrive = line.split()
        sailings.append(Sailing(parse_days(days), origin, _clock(depart), dest, _clock(arrive)))
    return sailings


def sailings_on(sailings: list, origin: str, day: date) -> list:
    """Sailings from origin that run on day, earliest first."""
    if day in CLOSED_DATES:
        return []
    found = [s for s in sailings if s.origin == origin and day.weekday() in s.days]
    return sorted(found, key=lambda s: s.depart)


def _departure(origin: str, day: date, sailing: Sailing) -> Departure:
    depart = datetime.combine(day, sailing.depart)
    arrive = datetime.combine(day, sailing.arrive)
    if arrive < depart:
        arrive += timedelta(days=1)
    return Departure(origin, sailing.dest, depart, arrive)


def next_departure(origin: str, when: datetime, sailings: list | None = None):
    """The first sailing from origin leaving at or after when, rolling over to tomorrow."""
    if sailings is None:
        sailings = parse_timetable(DEFAULT_TIMETABLE)
    start = when.date()
    today = sailings_on(sailings, origin, start)
    for sailing in today:
        if datetime.combine(start, sailing.depart) >= when:
            return _departure(origin, start, sailing)
    for offset in range(1, MAX_DAYS_AHEAD + 1):
        for sailing in today:
            return _departure(origin, start + timedelta(days=offset), sailing)
    return None

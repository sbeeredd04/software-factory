"""Next run times for standard 5-field (Vixie) cron expressions."""
from __future__ import annotations

from datetime import date, datetime, timedelta

MACROS = {
    "@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *", "@hourly": "0 * * * *",
}
MONTHS = {name: i for i, name in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}
DAYS = {name: i for i, name in enumerate(["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"])}
# (low, high, names) per field: minute, hour, day of month, month, day of week
FIELDS = ((0, 59, {}), (0, 23, {}), (1, 31, {}), (1, 12, MONTHS), (0, 7, DAYS))
SEARCH_YEARS = 400


def _number(token: str, low: int, high: int, names: dict) -> int:
    if token.upper() in names:
        return names[token.upper()]
    if not token.isdigit():
        raise ValueError(f"bad value {token!r}")
    value = int(token)
    if not low <= value <= high:
        raise ValueError(f"value {value} out of range {low}-{high}")
    return value


def _parse_field(text: str, low: int, high: int, names: dict) -> set[int]:
    values: set[int] = set()
    for part in text.split(","):
        if not part:
            raise ValueError(f"empty list item in {text!r}")
        base, slash, step_text = part.partition("/")
        if slash:
            if not step_text.isdigit() or int(step_text) == 0:
                raise ValueError(f"bad step in {part!r}")
            step = int(step_text)
        else:
            step = 1
        if base == "*":
            start, end = low, high
        elif "-" in base:
            a, _, b = base.partition("-")
            start, end = _number(a, low, high, names), _number(b, low, high, names)
            if start > end:
                raise ValueError(f"reversed range {base!r}")
        else:
            if slash:
                raise ValueError(f"step needs a range or * in {part!r}")
            start = end = _number(base, low, high, names)
        values.update(range(start, end + 1, step))
    return values


class CronExpr:
    def __init__(self, expr: str):
        if not isinstance(expr, str):
            raise ValueError("cron expression must be a string")
        text = expr.strip()
        if text.startswith("@"):
            if text.lower() not in MACROS:
                raise ValueError(f"unknown macro {text!r}")
            text = MACROS[text.lower()]
        fields = text.split()
        if len(fields) != 5:
            raise ValueError(f"expected 5 fields, got {len(fields)}")
        parsed = [_parse_field(f, lo, hi, names) for f, (lo, hi, names) in zip(fields, FIELDS)]
        self.minutes, self.hours, self.days, self.months, weekdays = (sorted(p) for p in parsed)
        self.weekdays = {d % 7 for d in weekdays}
        self.dom_star = fields[2].startswith("*")
        self.dow_star = fields[4].startswith("*")

    def day_matches(self, day: date) -> bool:
        if day.month not in self.months:
            return False
        dom_ok = day.day in self.days
        dow_ok = (day.isoweekday() % 7) in self.weekdays
        if self.dom_star or self.dow_star:
            return dom_ok and dow_ok
        return dom_ok or dow_ok

    def times_after(self, start: datetime):
        first = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
        day = first.date()
        last = day.replace(year=min(day.year + SEARCH_YEARS, 9999))
        while day <= last:
            if self.day_matches(day):
                for hour in self.hours:
                    for minute in self.minutes:
                        moment = datetime(day.year, day.month, day.day, hour, minute)
                        if moment >= first:
                            yield moment
            day += timedelta(days=1)


def next_runs(expr: str, start: datetime, n: int) -> list[datetime]:
    """The next n minute-aligned datetimes strictly after start that expr matches."""
    cron = CronExpr(expr)
    out: list[datetime] = []
    if n <= 0:
        return out
    for moment in cron.times_after(start):
        out.append(moment)
        if len(out) == n:
            break
    return out

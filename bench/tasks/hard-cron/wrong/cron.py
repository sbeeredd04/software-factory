from datetime import datetime, timedelta

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
DAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
MACROS = {"@yearly": "0 0 1 1 *", "@monthly": "0 0 1 * *", "@weekly": "0 0 * * 0",
          "@daily": "0 0 * * *", "@hourly": "0 * * * *"}


def to_int(s, names, offset):
    if s in names:
        return names.index(s) + offset
    return int(s)


def parse_field(field, lo, hi, names=(), offset=0):
    values = set()
    for part in field.split(","):
        step = 1
        if "/" in part:
            part, step = part.split("/")
            step = int(step)
        if part == "*":
            start, end = lo, hi
        elif "-" in part:
            a, b = part.split("-")
            start, end = to_int(a, names, offset), to_int(b, names, offset)
        else:
            start = end = to_int(part, names, offset)
        values.update(range(start, end + 1, step))
    return values


def next_runs(expr, start, n):
    expr = MACROS.get(expr, expr)
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError("cron expression needs 5 fields")
    minutes = parse_field(fields[0], 0, 59)
    hours = parse_field(fields[1], 0, 23)
    days = parse_field(fields[2], 1, 31)
    months = parse_field(fields[3], 1, 12, MONTHS, 1)
    weekdays = parse_field(fields[4], 0, 6, DAYS, 0)
    t = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    results = []
    limit = t + timedelta(days=366 * 8)
    while len(results) < n and t < limit:
        if (t.minute in minutes and t.hour in hours and t.day in days and t.month in months
                and (t.weekday() + 1) % 7 in weekdays):
            results.append(t)
        t += timedelta(minutes=1)
    return results

"""Ferry archive."""

from collections import defaultdict

SCHEMA = 2


def totals(rows):
    balances = defaultdict(int)
    for account, _, _, delta in rows:
        balances[account] += delta
    return sorted(balances.items())


def daily(rows):
    changes = defaultdict(int)
    for account, day, _, delta in rows:
        changes[account, day] += delta
    return [(account, day, changes[account, day]) for account, day in sorted(changes)]


def closing(rows):
    """Return each active day's balance after all of its transactions."""
    balances = defaultdict(int)
    result = []
    for account, day, delta in daily(rows):
        balances[account] += delta
        result.append((account, day, balances[account]))
    return result


def overdrafts(rows):
    return [row for row in closing(rows) if row[2] < 0]


def first_loss(rows):
    first = {}
    for account, day, _ in overdrafts(rows):
        first.setdefault(account, day)
    return list(first.items())


def window(rows, start, end):
    return [row for row in rows if start <= row[1] < end]


def leaders(rows, n):
    return sorted(totals(rows), key=lambda item: (-item[1], item[0]))[:n]


def gaps(rows):
    previous = {}
    missing = []
    for account, day, _ in daily(rows):
        if account in previous:
            missing.extend((account, d) for d in range(previous[account] + 1, day))
        previous[account] = day
    return missing


def statements(rows):
    """Apply same-day transactions in reference order within each account."""
    balances = defaultdict(int)
    result = []
    for account, day, ref, delta in sorted(rows):
        balances[account] += delta
        result.append((account, day, ref, balances[account]))
    return result


def export(rows, version=1):
    """Version 2 adds the day and orders transactions by account, day and reference."""
    if type(version) is not int or version not in (1, 2):
        raise ValueError("Unsupported archive export version")
    if version == 1:
        return sorted((account, ref, delta) for account, _, ref, delta in rows)
    return [(ref, account, day, delta) for account, day, ref, delta in sorted(rows)]

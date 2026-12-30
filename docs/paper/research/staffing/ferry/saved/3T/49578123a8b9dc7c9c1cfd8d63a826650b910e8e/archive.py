"""Ferry reports over immutable (account, day, ref, delta) archive rows."""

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
    balances = defaultdict(int)
    result = []
    for account, day, change in daily(rows):
        balances[account] += change
        result.append((account, day, balances[account]))
    return result


def overdrafts(rows):
    return [entry for entry in closing(rows) if entry[2] < 0]


def first_loss(rows):
    first = {}
    for account, day, _ in overdrafts(rows):
        first.setdefault(account, day)
    return sorted(first.items())


def window(rows, start, end):
    return [row for row in rows if start <= row[1] < end]


def leaders(rows, n):
    return sorted(totals(rows), key=lambda item: (-item[1], item[0]))[:n]


def gaps(rows):
    result = []
    previous = {}
    for account, day, _ in daily(rows):
        if account in previous:
            result.extend((account, missing) for missing in range(previous[account] + 1, day))
        previous[account] = day
    return result


def statements(rows):
    balances = defaultdict(int)
    result = []
    for account, day, ref, delta in sorted(rows):
        balances[account] += delta
        result.append((account, day, ref, balances[account]))
    return result


def export(rows, version=1):
    """Sort by account and ref in version 1, or account, day and ref in version 2."""
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unsupported archive export version")
    if version == 1:
        return sorted((account, ref, delta) for account, _, ref, delta in rows)
    return [(ref, account, day, delta) for account, day, ref, delta in sorted(rows)]

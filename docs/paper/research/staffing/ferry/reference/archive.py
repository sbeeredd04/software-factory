from collections import defaultdict

SCHEMA = 2


def totals(rows):
    sums = defaultdict(int)
    for account, _, _, delta in rows:
        sums[account] += delta
    return sorted(sums.items())


def daily(rows):
    sums = defaultdict(int)
    for account, day, _, delta in rows:
        sums[account, day] += delta
    return sorted((account, day, total) for (account, day), total in sums.items())


def closing(rows):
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
    return sorted(first.items())


def window(rows, start, end):
    return [row for row in rows if start <= row[1] < end]


def leaders(rows, n):
    return sorted(totals(rows), key=lambda pair: (-pair[1], pair[0]))[:n]


def gaps(rows):
    last = {}
    result = []
    for account, day, _ in daily(rows):
        if account in last:
            result.extend((account, d) for d in range(last[account] + 1, day))
        last[account] = day
    return result


def statements(rows):
    balances = defaultdict(int)
    result = []
    for account, day, ref, delta in sorted(rows):
        balances[account] += delta
        result.append((account, day, ref, balances[account]))
    return result


def export(rows, version=1):
    if version == 1:
        return sorted((account, ref, delta) for account, _, ref, delta in rows)
    if version == 2:
        return [(ref, account, day, delta) for account, day, ref, delta in sorted(rows)]
    raise ValueError('unsupported schema')

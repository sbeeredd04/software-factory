"""Deterministic fixtures for the market section."""

from collections import Counter
from copy import deepcopy
from itertools import groupby


def _streak(days):
    runs = groupby(enumerate(days), key=lambda item: item[1] - item[0])
    return max((len(list(group)) for _, group in runs), default=0)


def _top(values):
    return min(values, key=lambda key: (-values[key], key), default=None)


def _catch(rows):
    days = sorted({r[0] for r in rows})
    boats = sorted({r[1] for r in rows})
    zones = sorted({r[2] for r in rows})
    species = sorted({r[3] for r in rows})
    kept = sum(r[4] for r in rows)
    released = sum(r[5] for r in rows)
    encounters = sorted(r[4] + r[5] for r in rows)
    daily = {d: sum(r[4] for r in rows if r[0] == d) for d in days}
    freed = {d: sum(r[5] for r in rows if r[0] == d) for d in days}
    totals = {s: sum(r[4] for r in rows if r[3] == s) for s in species}
    seen = {s: sum(r[4] + r[5] for r in rows if r[3] == s) for s in species}
    roster = {b: sorted({r[3] for r in rows if r[1] == b}) for b in boats}
    dates = {b: [r[0] for r in rows if r[1] == b] for b in boats}
    visits = Counter(r[:2] for r in rows)
    yield 'total', kept
    yield 'release_pct', 100 * released // max(1, kept + released)
    yield 'boats', boats
    yield 'by_species', totals
    yield 'zone_balance', {z: sum(r[4] - r[5] for r in rows if r[2] == z) for z in zones}
    yield 'daily', [(d, daily[d], freed[d]) for d in days]
    yield 'peak', _top({d: daily[d] + freed[d] for d in days})
    yield 'leader', _top({b: sum(r[4] for r in rows if r[1] == b) for b in boats})
    yield 'ranking', sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))
    yield 'biggest', max(rows, key=lambda r: r[4], default=None)
    yield 'all_released', [s for s in species if seen[s] and not totals[s]]
    yield 'mixed', sum(r[4] > 0 and r[5] > 0 for r in rows)
    yield 'range', {b: (min(ds), max(ds)) for b, ds in dates.items()}
    yield 'absent', [d for d in range(days[0], days[-1]) if d not in daily] if days else []
    yield 'streak', _streak(days)
    yield 'diversity', {z: len({r[3] for r in rows if r[2] == z}) for z in zones}
    yield 'roster', roster
    yield 'overlap', [(b, s) for b in boats for s in roster[b]
                      if len({r[2] for r in rows if r[1] == b and r[3] == s}) > 1]
    yield 'repeat', sorted(pair for pair, n in visits.items() if n > 1)
    yield 'fleet_days', sum(len({r[1] for r in rows if r[0] == d}) >= 2 for d in days)
    yield 'running', [(d, sum(daily[t] for t in days if t <= d)) for d in days]
    yield 'median', encounters[(len(rows) - 1) // 2] if rows else 0
    yield 'deltas', [(d, daily[d] - daily[p]) for p, d in zip(days, days[1:])]
    yield 'favorites', {b: _top({s: sum(r[4] for r in rows if r[1] == b and r[3] == s)
                                for s in roster[b]}) for b in boats}


def _sale(rows):
    sold = [r for r in rows if r['buyer'] and r['price'] >= r['reserve']]
    gross = {r['lot']: r['kg'] * r['price'] for r in sold}
    fees = {lot: (3 * value + 99) // 100 for lot, value in gross.items()}
    kg = sum(r['kg'] for r in sold)
    sellers = sorted({r['seller'] for r in rows})
    by_seller = {s: [r for r in sold if r['seller'] == s] for s in sellers}
    active = {s: rs for s, rs in by_seller.items() if rs}
    buyers = sorted({r['buyer'] for r in sold})
    wins = {b: [r for r in sold if r['buyer'] == b] for b in buyers}
    spend = {b: sum(gross[r['lot']] for r in wins[b]) for b in buyers}
    pairs = sorted({(r['seller'], r['buyer']) for r in sold})
    yield 'count', len(sold)
    yield 'gross', sum(gross.values())
    yield 'weight', kg
    yield 'average', sum(gross.values()) // max(1, kg)
    yield 'unsold', [r['lot'] for r in rows if r['lot'] not in gross]
    yield 'no_bid', sum(not r['buyer'] for r in rows)
    yield 'discount', sorted((r['lot'], r['reserve'] - r['price']) for r in rows
                             if r['buyer'] and r['price'] < r['reserve'])
    yield 'exact', sorted(r['lot'] for r in sold if r['price'] == r['reserve'])
    yield 'receipts', {s: sum(gross[r['lot']] for r in rs) for s, rs in active.items()}
    yield 'invoices', {b: (sum(r['kg'] for r in wins[b]), spend[b]) for b in buyers}
    yield 'manifest', {b: [r['lot'] for r in wins[b]] for b in buyers}
    yield 'best', _top(gross)
    yield 'first', next(iter(gross), None)
    yield 'winner', _top(spend)
    yield 'premium', sum(r['kg'] * (r['price'] - r['reserve']) for r in sold)
    yield 'fees', sum(fees.values())
    yield 'net', {s: sum(gross[r['lot']] - fees[r['lot']] for r in rs) for s, rs in active.items()}
    yield 'price_range', {s: (min(r['price'] for r in rs), max(r['price'] for r in rs))
                          for s, rs in active.items()}
    yield 'repeat', [b for b in buyers if len(wins[b]) > 1]
    yield 'pairs', [(s, b, sum(gross[r['lot']] for r in active[s] if r['buyer'] == b))
                    for s, b in pairs]
    yield 'rank', sorted(((r['lot'], r['price']) for r in sold), key=lambda p: (-p[1], p[0]))
    yield 'clearance', {s: 100 * len(by_seller[s]) // sum(r['seller'] == s for r in rows)
                        for s in sellers}
    yield 'streak', _streak([i for i, r in enumerate(rows) if r['lot'] in gross])
    yield 'running', [(r['lot'], sum(gross.get(t['lot'], 0) for t in rows[:i + 1]))
                      for i, r in enumerate(rows)]


def cases():
    a = (4, 'B', 'reef', 'cod', 3, 2)
    b = (2, 'A', 'bay', 'ray', 0, 5)
    c = (4, 'A', 'reef', 'cod', 3, 2)
    d = (5, 'B', 'bay', 'cod', 0, 0)
    e = (1, 'B', 'bay', 'eel', 6, 0)
    f = (3, 'C', 'bay', 'ray', 1, 8)
    g = (9, 'A', 'bank', 'cod', 2, 0)
    h = (5, 'B', 'bank', 'eel', 0, 3)
    for rows in ([], [d], [b], [e], [a, c], [a, b], [a, a, d, b, h],
                 [g, h, a, f, d, e, c, b], [f, f, b, c, h, d, a, g, e]):
        for name, expected in _catch(rows):
            yield 'catch_' + name, deepcopy(rows), deepcopy(expected)

    keys = 'lot seller buyer kg price reserve'.split()
    a = ('Z', 'S', 'Y', 2, 50, 45)
    b = ('A', 'T', 'X', 1, 100, 100)
    c = ('K', 'S', '', 5, 90, 0)
    d = ('B', 'S', 'X', 3, 27, 30)
    e = ('H', 'T', 'Y', 7, 0, 0)
    f = ('F', 'S', 'Y', 1, 1, 0)
    g = ('C', 'U', 'W', 2, 12, 13)
    h = ('D', 'S', 'X', 6, 50, 50)
    i = ('E', 'S', 'Y', 2, 1, 1)
    for source in ([], [c], [e], [f], [a, b], [c, g, d], [a, i, c, f, g, e, b],
                   [c, h, e, a, g, b, d, f, i], [g, d, i, h, c, a, f, b, e]):
        rows = [dict(zip(keys, values)) for values in source]
        for name, expected in _sale(rows):
            yield 'sale_' + name, deepcopy(rows), deepcopy(expected)

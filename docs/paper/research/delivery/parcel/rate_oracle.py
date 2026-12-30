"""Deterministic parcel rate expectations for small manifests."""

from itertools import accumulate
from random import Random


def _cube(side, divisor=125):
    return (side**3 + divisor - 1) // divisor


def _charges(rows):
    n = len(rows)
    ids = range(n)
    z = [r[0] for r in rows]
    mass = [r[1] for r in rows]
    side = [r[2] for r in rows]
    express = [r[3] in (1, 3) for r in rows]
    fragile = [r[3] in (2, 3) for r in rows]
    d = list(map(_cube, side))
    w = list(map(max, d, mass))
    c = [10 + z[i] * w[i] for i in ids]
    total = sum(c)
    groups = {a: [i for i in ids if z[i] == a] for a in range(1, 6)}
    observed = [a for a in groups if groups[a]]
    bills = {a: sum(c[i] for i in g) for a, g in groups.items()}
    yield (
        "dimensional",
        (
            sum(w),
            total - 10 * n - sum(a * m for a, m in zip(z, mass)),
            tuple(i for i in ids if d[i] > mass[i]),
        ),
    )
    fees = [max(0, s - 15) * 10 * (1 + f) for s, f in zip(side, fragile)]
    high = max(fees, default=0)
    yield "girth", (sum(fees), high, fees.count(high))
    remote = tuple(
        0 if a < 4 else 13 if z.index(a) == i else 4 for i, a in enumerate(z)
    )
    yield "remote", (remote, 13 * sum(a > 3 for a in z) - sum(remote))
    tax = tuple((bills[a] * (a + 3) + 99) // 100 for a in groups)
    yield "tax", (tax, total + sum(tax))

    def merge(g):
        return 10 + z[g[0]] * max(sum(mass[i] for i in g), sum(d[i] for i in g))

    price = sum(c[i] for i in ids if express[i])
    for g in groups.values():
        ordinary = [i for i in g if not express[i]]
        if ordinary:
            price += merge(ordinary)
    yield "pool", (price, total - price)
    free = tuple(
        sorted(min(g, key=mass.__getitem__) for g in groups.values() if len(g) >= 3)
    )
    yield "sample", (free, sum(c[i] for i in free))
    best = tuple(sorted(ids, key=lambda i: (not express[i], -c[i], i))[:3])
    yield "priority", (best, sum(w[i] for i in best))
    premiums = [3 * ((c[i] + 39) // 40) if fragile[i] else 0 for i in ids]
    yield (
        "cover",
        (sum(min(x, 15) for x in premiums), tuple(i for i in ids if premiums[i] > 15)),
    )
    lanes = []
    for a, g in groups.items():
        rush = [i for i in g if express[i]]
        if rush:
            lanes.append((len(rush), sum(c[i] for i in rush), -a))
    size, bill, negative = max(lanes, default=(0, 0, 1))
    yield "lane", (-negative, size, bill)
    saves = [
        (c[i] + c[i + 1] - merge([i, i + 1]), -i)
        for i in range(n - 1)
        if z[i] == z[i + 1]
    ]
    saving, neg = max(saves, default=(0, 1))
    yield "merge", (-neg, saving)
    chosen = sorted((i for i in ids if c[i] > 65), key=lambda i: -c[i])[:2]
    yield "pass", (tuple(sorted(chosen)), total - sum(c[i] - 65 for i in chosen))
    points, redeem = 0, []
    for i, x in enumerate(c):
        if points >= 8:
            redeem.append(i)
            points -= 8
        points += x // 25
    yield "points", (tuple(redeem), points, total - 6 * len(redeem))
    split = {}
    for i, (zone, m, s, _) in enumerate(rows):
        half = _cube((s + 1) // 2)
        pair = 20 + zone * (max(m // 2, half) + max(m - m // 2, half))
        if m > 1 and pair < c[i]:
            split[i] = c[i] - pair
    yield "split", (tuple(split), sum(split.values()))
    bands = [
        [i for i in ids if lo < w[i] <= hi]
        for lo, hi in [(0, 10), (10, 25), (25, 50), (50, 111)]
    ]
    yield "bands", (tuple(map(len, bands)), tuple(sum(c[i] for i in g) for g in bands))
    deltas = [y - x for x, y in zip([0] + z, z + [0])]
    legs = [3 * abs(t) + 2 * (t > 0) for t in deltas]
    yield "detour", (sum(legs), max(legs), sum(t > 0 for t in deltas))
    pallet = {a: 100 * ((sum(w[i] for i in groups[a]) + 79) // 80) for a in observed}
    yield (
        "pallet",
        (sum(pallet.values()), tuple(a for a in observed if pallet[a] < bills[a])),
    )
    cache, evicted, cost = [], [], 0
    for a in z:
        if a in cache:
            cache.remove(a)
        else:
            cost += 7
            if len(cache) == 2:
                evicted.append(cache.pop())
        cache.insert(0, a)
    yield "labels", (cost, tuple(evicted), tuple(cache))
    charged = [0] * n
    for g in groups.values():
        remaining = 200
        for i in g:
            charged[i] = min(c[i], remaining)
            remaining -= charged[i]
    yield (
        "ceiling",
        (tuple(charged), sum(0 < x < y for x, y in zip(charged, c)), charged.count(0)),
    )
    extra = [max(0, _cube(side[i] + 2) - w[i]) if fragile[i] else 0 for i in ids]
    yield (
        "padding",
        (
            sum(x * a for x, a in zip(extra, z)),
            sum(x > 0 for x in extra),
            max(extra, default=0),
        ),
    )
    dense = tuple(i for i in ids if mass[i] > 2 * d[i])
    light = tuple(i for i in ids if d[i] > 2 * mass[i])
    yield "density", (dense, light, total - sum(c[i] for i in dense + light))
    refunds, budget = [0] * n, 90
    for i in sorted(ids, key=lambda i: -c[i]):
        if fragile[i]:
            refunds[i] = min(budget, c[i] // 2)
            budget -= refunds[i]
    yield "claims", (tuple(refunds), budget)
    lockers = [8, 12, 16, 20]
    assigned = []
    for s in side:
        fit = min((x for x in lockers if x >= s), default=0)
        if fit:
            lockers.remove(fit)
        assigned.append(fit)
    yield "locker", (tuple(assigned), sum(c[i] for i in ids if not assigned[i]))
    choices = [
        (j - i, -i, sum(c[i:j]))
        for i in ids
        for j in range(i + 1, n + 1)
        if sum(c[i:j]) <= 300
    ]
    length, neg, cost = max(choices, default=(0, 1, 0))
    yield "bundle", (-neg, length, cost)
    savings = {
        a: sum(a * (w[i] - max(mass[i], _cube(side[i], 200))) for i in groups[a])
        for a in observed
    }
    winner = max(observed, key=savings.get, default=-1)
    yield "divisor", (sum(savings.values()), winner, savings.get(winner, 0))
    exact = list(accumulate((c[i] * (12 if express[i] else 7) for i in ids), initial=0))
    yield (
        "fuel",
        (tuple(y // 100 - x // 100 for x, y in zip(exact, exact[1:])), exact[-1] % 100),
    )
    spans = {a: groups[a][-1] - groups[a][0] for a in observed}
    winner = max(observed, key=spans.get, default=-1)
    gap = spans.get(winner, 0)
    yield "span", (winner, gap, gap + 1 - len(groups[winner]) if observed else 0)
    adjusted = c.copy()
    for a in observed:
        adjusted[groups[a][-1]] += max(0, 100 - bills[a])
    yield "minimum", (tuple(adjusted), sum(adjusted) - total)
    cuts = [i for i in ids if not i or z[i] < z[i - 1] or express[i] != express[i - 1]]
    trips = list(zip(cuts, cuts[1:] + [n]))
    yield (
        "dispatch",
        (tuple(sum(w[i:j]) for i, j in trips), sum(8 + max(z[i:j]) for i, j in trips)),
    )
    alternative = [
        16 + 4 * sum(x > t for t in (5, 8, 11, 14, 17)) + 2 * max(x - 20, 0) for x in w
    ]
    yield (
        "steps",
        (
            sum(alternative),
            tuple(i for i in ids if c[i] < alternative[i]),
            sum(x == y for x, y in zip(c, alternative)),
        ),
    )
    costs = [sum(abs(a - zone) * weight for zone, weight in zip(z, w)) for a in groups]
    low = min(costs)
    yield (
        "center",
        (1 + costs.index(low), low, costs.count(low)) if rows else (-1, 0, 0),
    )


def cases():
    rng = Random(36419)
    samples = [
        [],
        [(1, 1, 1, 0)],
        [(5, 60, 24, 3)],
        [(4, 10, 5, 2)] * 7,
        [(1, 10, 5, 1), (5, 10, 5, 1)],
        [(4, 10, 5, 1), (3, 10, 5, 1), (4, 10, 5, 1), (5, 10, 5, 1), (3, 10, 5, 1)],
        [
            (1, 5, 5, 0),
            (2, 8, 10, 0),
            (3, 11, 10, 0),
            (4, 14, 10, 0),
            (5, 17, 10, 0),
            (5, 20, 10, 0),
        ],
        [(5, 38, 5, 3), (5, 39, 5, 3), (5, 40, 5, 3), (5, 1, 23, 3)],
        [(1, 10, 8, 0), (2, 25, 12, 1), (3, 50, 16, 2), (4, 51, 20, 3)],
        [(4, 60, 5, 0), (4, 2, 20, 0), (4, 60, 5, 0), (4, 2, 20, 0)],
    ]
    for length in range(2, 22):
        rows = [
            (
                rng.randint(1, 5),
                rng.randint(1, 60),
                rng.randint(1, 24),
                rng.randrange(4),
            )
            for _ in range(length)
        ]
        if length % 2:
            rows[-1] = rows[0]
        samples.append(rows)
    for rows in samples:
        for name, expected in _charges(rows):
            yield "rate_" + name, rows.copy(), expected

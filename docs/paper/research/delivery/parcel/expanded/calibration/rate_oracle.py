"""Independent print-room expectations."""

from itertools import accumulate, groupby
from random import Random


def _prices(rows):
    n = len(rows)
    ids = range(n)
    v = [p * c for s, p, c, k in rows]
    b = [a * (s + k) for a, (s, p, c, k) in zip(v, rows)]
    total = sum(b)
    sheets = [(p + 1) // 2 * c for s, p, c, k in rows]
    stocks = {s: [i for i in ids if rows[i][0] == s] for s in range(1, 6)}
    vs = {s: sum(v[i] for i in group) for s, group in stocks.items()}
    bs = {s: sum(b[i] for i in group) for s, group in stocks.items()}
    yield (
        "duplex",
        (
            sum(sheets),
            2 * sum(sheets) - sum(v),
            sum(rows[i][0] * sheets[i] for i in ids),
        ),
    )
    plates = [(s, k) for s, p, c, k in rows]
    first = tuple(i for i in ids if plates.index(plates[i]) == i)
    yield "plates", (7 * len(first) + 2 * n, first)
    price = [a + 2 * min(a, 40) + 2 * min(a, 12) for a in v]
    yield "progressive", (sum(price), sum(a > 40 for a in v), max(price, default=0))
    due = [max(t - 70, 0) for t in accumulate(b, initial=0)]
    yield "coupons", (max(0, 70 - total), tuple(y - x for x, y in zip(due, due[1:])))
    eligible = tuple(s for s in bs if bs[s] >= 120)
    yield "rebate", (sum(bs[s] // 8 for s in eligible), eligible)
    changes = [
        4 * (x[0] != y[0]) + 2 * abs(x[3] - y[3]) for x, y in zip(rows, rows[1:])
    ]
    high = max(changes, default=0)
    yield "switch", (sum(changes), changes.index(high) + 1 if changes else -1, high)
    windows = [sum(b[i : i + 3]) for i in range(n - 2)]
    j = windows.index(max(windows)) if windows else -1
    yield (
        "gallery",
        (
            j,
            max(windows, default=0),
            len({a[3] for a in rows[j : j + 3]}) if windows else 0,
        ),
    )
    free = tuple(
        sum(p for s, p, c, k in rows if k == level and k > 0) for level in range(4)
    )
    yield "proofs", (total - sum(p * (s + k) for s, p, c, k in rows if k), free)
    mid = sorted(b)[(n - 1) // 2] if n else 0
    yield "median", (mid, sum(x > mid for x in b), sum(abs(x - mid) for x in b))
    pad = [(-p % 4) * c for s, p, c, k in rows]
    yield (
        "booklets",
        (
            sum(pad),
            sum(rows[i][2] for i in ids if pad[i]),
            tuple(i for i in ids if pad[i] >= 10),
        ),
    )
    runs = tuple(
        sum(v[i] for i in g) for _, g in groupby(ids, key=lambda i: rows[i][0])
    )
    yield "batches", (runs, sum(6 + (x + 24) // 25 for x in runs))
    alt = [22 + 2 * x for x in v]
    yield (
        "break_even",
        (
            sum(map(min, b, alt)),
            tuple(i for i in ids if alt[i] < b[i]),
            sum(x == y for x, y in zip(alt, b)),
        ),
    )
    loads, assignment = [0, 0], []
    for x in v:
        j = loads.index(min(loads))
        assignment.append(j)
        loads[j] += x
    yield "trays", (*loads, tuple(assignment))
    waste = [(v[i] + 14) // 15 + (rows[i][3] == 3) for i in ids]
    yield (
        "loss",
        (sum(waste), sum(waste[i] * rows[i][0] for i in ids), max(waste, default=0)),
    )
    discounted = tuple(sorted(i for g in stocks.values() for i in g[2::3]))
    yield "discount", (discounted, sum(b[i] // 4 for i in discounted))
    order = tuple(sorted((s for s in vs if vs[s]), key=lambda s: (-vs[s], s)))
    yield "catalog", (order, sum(vs[s] for s in order[:2]))
    prefix = list(accumulate(b, initial=0))
    count = sum(t <= 250 for t in prefix) - 1
    yield "budget", (count, 250 - prefix[count], count if count < n else -1)
    yield (
        "overrun",
        (
            sum(max(y - x, 0) for x, y in zip(v, v[1:])),
            tuple(i for i in range(1, n) if v[i] >= 2 * v[i - 1]),
        ),
    )
    order = tuple(sorted(ids, key=lambda i: (b[i] // v[i], -v[i], i))[:4])
    yield "quotes", (order, sum(b[i] for i in order))
    repeats = [i for i in ids if rows.index(rows[i]) != i]
    saved = sum(b[i] - v[i] for i in repeats)
    yield "repeat", (total - saved, len(repeats), saved)
    fees = tuple(
        (b[i] + 4) // 5 if p <= 8 and c <= 2 else 0
        for i, (s, p, c, k) in enumerate(rows)
    )
    yield "rush", (fees, total + sum(fees))
    cartons = []
    for x in v:
        if not cartons or cartons[-1] + x > 90:
            cartons.append(0)
        cartons[-1] += x
    yield "cartons", (tuple(cartons), sum(max(0, 90 - x) for x in cartons))
    yield (
        "signature",
        (sum((x + 31) // 32 for x in vs.values()), tuple(-x % 32 for x in vs.values())),
    )
    groups = [list(g) for ok, g in groupby(ids, key=lambda i: rows[i][3] >= 2) if ok]
    group = max(groups, key=len, default=[])
    yield "peak", (group[0] if group else -1, len(group), sum(b[i] for i in group))

    def rounded(x):
        return (7 * x + 50) // 100

    cost = sum(map(rounded, b))
    yield "commission", (cost, rounded(total), cost - rounded(total))
    pairs = [min(b[i], b[j]) for g in stocks.values() for i, j in zip(g[::2], g[1::2])]
    yield (
        "pairing",
        (sum(pairs), tuple(sorted(g[-1] for g in stocks.values() if len(g) % 2))),
    )
    times = list(accumulate((x + 5) // 6 for x in v))
    minutes = sum((x + 5) // 6 for x in v)
    yield (
        "capacity",
        (minutes, next((i for i in ids if times[i] > 30), -1), max(0, minutes - 30)),
    )
    diff = [abs(total - 2 * t) for t in prefix[1:-1]]
    yield "balance", (diff.index(min(diff)) + 1, min(diff)) if diff else (-1, 0)
    reserve, rejected = [60] * 5, []
    for i, (s, p, c, k) in enumerate(rows):
        if v[i] <= reserve[s - 1]:
            reserve[s - 1] -= v[i]
        else:
            rejected.append(i)
    yield "reserve", (tuple(rejected), 300 - sum(reserve), sum(reserve))
    crossings, other = [], 0
    for level in range(4):
        g = [i for i in ids if rows[i][3] == level]
        for i, t in zip(g, accumulate(b[i] for i in g)):
            if t >= 100:
                crossings.append(i)
                break
        else:
            other += sum(b[i] for i in g)
    yield "threshold", (tuple(sorted(crossings)), other)


def cases():
    rng = Random(85291)
    samples = [
        [],
        [(1, 1, 1, 0)],
        [(5, 20, 9, 3)],
        [(3, 11, 2, 0)] * 7,
        [(1, 10, 5, 1), (2, 10, 5, 1), (1, 10, 5, 1)],
        [(2, 8, 2, 2), (3, 8, 2, 1), (2, 8, 2, 2), (3, 8, 2, 1)],
        [(1, 12, 1, 0), (2, 10, 4, 1), (3, 15, 6, 2), (4, 20, 9, 3)],
        [(5, 10, 5, 0), (5, 2, 6, 1), (5, 1, 9, 1), (5, 1, 1, 0)],
    ]
    for n in range(2, 24):
        batch = [
            (rng.randint(1, 5), rng.randint(1, 20), rng.randint(1, 9), rng.randrange(4))
            for _ in range(n)
        ]
        if n % 2:
            batch[-1] = batch[0]
        samples.append(batch)
    for rows in samples:
        for name, expected in _prices(rows):
            yield "rate_" + name, rows.copy(), expected

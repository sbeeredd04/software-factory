"""Reference schedules for parcel pickups."""

from functools import cache
from itertools import combinations
from random import Random

DAY = range(12)


def samples():
    yield []
    yield [(0, 12, 5)]
    yield [(3, 4, 1)] * 9
    yield [(i, 12 - i, i % 5 + 1) for i in range(6)]
    yield [(i, i + 1, 3) for i in reversed(DAY)]
    yield [(0, 4, 2), (4, 8, 2), (8, 12, 1), (0, 8, 4), (4, 8, 2)]
    rng = Random(93017)
    for n in range(1, 25):
        yield [(*sorted(rng.sample(range(13), 2)), rng.randint(1, 5)) for _ in range(n)]


def best(xs, fn=min):
    value = fn(xs, default=0)
    return value, tuple(i for i, x in enumerate(xs) if x == value)


def reports(rows):
    ids = range(len(rows))
    s, e, w = ([r[k] for r in rows] for k in range(3))
    ticks = [set(range(a, b)) for a, b, _ in rows]
    active = [{i for i in ids if t in ticks[i]} for t in DAY]

    def weight(group):
        return sum(w[i] for i in group)

    def indices(group):
        return tuple(sorted(group))

    def common(groups):
        return indices(set.intersection(*groups))

    load = list(map(weight, active))
    v, ts = best(load, max)
    yield "crest", (v, ts, common([active[t] for t in ts]))
    reduced = [[weight(g - {i}) for g in active] for i in ids]
    v, js = best(list(map(max, reduced)))
    yield "guard", (v, js, weight(js))
    pairs = list(combinations(ids, 2))
    cross = tuple(
        (i, j)
        for i, j in pairs
        if s[i] < s[j] < e[i] < e[j] or s[j] < s[i] < e[j] < e[i]
    )
    yield (
        "cross",
        (
            cross,
            sum(len(ticks[i] & ticks[j]) for i, j in cross),
            len(set().union(*cross)),
        ),
    )
    inside = [{j for j in ids if s[i] < s[j] and e[j] < e[i]} for i in ids]
    counts = tuple(map(len, inside))
    yield "nesting", (counts, *best(counts, max))
    costs, cuts = [], []
    for t in range(1, 12):
        before = weight(i for i in ids if e[i] <= t)
        after = weight(i for i in ids if s[i] >= t)
        cuts.append(sum(w) - before - after)
        costs.append(abs(before - after) + cuts[-1])
    v, js = best(costs)
    yield "splits", (v, tuple(i + 1 for i in js), tuple(cuts[i] for i in js))
    rooms = []
    assignments = [0] * len(rows)
    for i in sorted(ids, key=s.__getitem__):
        if all(g & ticks[i] for g in rooms):
            rooms.append(set())
        j = next(j for j, g in enumerate(rooms) if not g & ticks[i])
        rooms[j].update(ticks[i])
        assignments[i] = j + 1
    yield "berths", (tuple(assignments), len(rooms), tuple(map(len, rooms)))
    keep = set()
    for i in ids:
        if all(weight(active[t] & keep) + w[i] <= 7 for t in ticks[i]):
            keep.add(i)
    yield (
        "admit",
        (indices(keep), sum(w) - weight(keep), tuple(weight(a & keep) for a in active)),
    )
    keep = set(ids)
    lost = 0
    drops = []
    for t, a in enumerate(active):
        while weight(a & keep) > 7:
            i = max(a & keep, key=lambda j: (e[j], -w[j], j))
            keep.remove(i)
            drops.append(i)
            lost += e[i] - t
    yield "overflow", (tuple(drops), lost, indices(keep))

    @cache
    def paths(t):
        out = [()]
        for i in ids:
            if s[i] >= t:
                out.extend((i,) + p for p in paths(e[i]))
        return out

    routes = paths(0)
    p = min(routes, key=lambda p: (-weight(p), len(p), p))
    yield "value", (weight(p), p)
    v, js = best(list(map(len, routes)), max)
    yield "options", (len(routes), v, len(js))
    chains = [
        p
        for p in routes
        if all(s[j] == (e[p[k - 1]] if k else 0) for k, j in enumerate(p))
    ]
    v, js = best([e[p[-1]] if p else 0 for p in chains], max)
    yield "chain", (v, len(js), min(chains[i] for i in js))
    for n in range(13):
        hits = [
            p for p in combinations(DAY, n) if all(not g.isdisjoint(p) for g in ticks)
        ]
        if hits:
            yield "checkpoint", (n, len(hits), hits[0])
            break
    used = set()
    starts = []
    delay = 0
    for a, b, _ in rows:
        for d in range(13 - b):
            g = set(range(a + d, b + d))
            if not used & g:
                used.update(g)
                starts.append(a + d)
                delay += d
                break
        else:
            starts.append(-1)
    yield "stagger", (tuple(starts), delay, tuple(i for i in ids if starts[i] < 0))
    todo = set(ids)
    served = []
    for t, g in enumerate(active):
        if g & todo:
            i = min(g & todo, key=lambda j: (e[j], -w[j], j))
            served.append((t, i))
            todo.remove(i)
    yield "courier", (tuple(served), indices(todo), weight(todo))

    def bill(profile):
        return sum(2 * x + 3 * max(0, x - 4) for x in profile)

    total = bill(load)
    savings = tuple(total - bill(r) for r in reduced)
    yield "tariff", (total, savings, best(savings, max)[1])
    losses = [set.union(*active[t : t + 3]) for t in range(10)]
    v, ts = best(list(map(weight, losses)))
    yield "outage", (v, ts, common([losses[t] for t in ts]))
    scores = tuple(sum(load[t - d] for t in (0, 4, 8)) for d in DAY)
    yield "shifts", (scores, *best(scores))
    runs, zeros = [], []
    a = 0
    for b in range(1, 13):
        if b == 12 or load[b] != load[a]:
            if load[a]:
                runs.append((a, b, load[a]))
            else:
                zeros.append(b - a)
            a = b
    yield "plateaus", (tuple(runs), len(zeros), max(zeros, default=0))
    delta = [x - y for x, y in zip(load, [0] + load)]
    v, ts = best(delta, max)
    yield "ramps", (v, ts if v else (), -sum(x for x in delta if x < 0))
    links = []
    for t in DAY:
        left, right = [
            sorted((i for i in ids if a[i] == t), key=lambda i: -w[i]) for a in (e, s)
        ]
        links.extend(zip(left, right))
    yield (
        "handoffs",
        (
            tuple(links),
            sum(abs(w[i] - w[j]) for i, j in links),
            indices({i for i, j in links} & {j for i, j in links}),
        ),
    )
    nxt = tuple(
        min((j for j in ids if s[j] >= b), key=lambda j: (s[j], e[j], j), default=-1)
        for b in e
    )
    yield (
        "release",
        (
            nxt,
            sum(s[j] - b for j, b in zip(nxt, e) if j >= 0),
            tuple(i for i in ids if nxt.count(i) > 1),
        ),
    )
    solo = tuple(active.count({i}) for i in ids)
    yield (
        "solo",
        (solo, tuple(i for i in ids if not solo[i]), sum(w[i] * solo[i] for i in ids)),
    )
    v, ts = best(
        [max(b - a for b in range(a, 13) if sum(load[a:b]) <= 10) for a in DAY], max
    )
    yield "respite", (v, ts if v else (), len({t for a in ts for t in range(a, a + v)}))
    cost = tuple(
        sum(w[i] * min(abs(t - u) for u in ticks[i]) for i in ids) for t in DAY
    )
    yield "balance", (*best(cost), cost)
    groups = [{i} for i in ids]
    edges = 0
    for i, j in pairs:
        if len(ticks[i] & ticks[j]) >= 2:
            edges += 1
            a, b = [next(g for g in groups if k in g) for k in (i, j)]
            if a != b:
                groups.remove(b)
                a.update(b)
    yield (
        "interlock",
        (indices(map(indices, groups)), max(map(weight, groups), default=0), edges),
    )
    free = [(i, j) for i, j in pairs if not ticks[i] & ticks[j]]
    v, js = best([w[i] * w[j] for i, j in free], max)
    chosen = tuple(free[j] for j in js)
    yield (
        "product",
        (
            v,
            chosen,
            min((max(s[i], s[j]) - min(e[i], e[j]) for i, j in chosen), default=0),
        ),
    )
    wins = [min(g, key=lambda i: (-w[i], s[i], i), default=-1) for g in active]
    yield (
        "priority",
        (
            tuple(wins.count(i) for i in ids),
            indices(set(ids) - set(wins)),
            sum(i != j and min(i, j) >= 0 for i, j in zip(wins, wins[1:])),
        ),
    )
    jobs, drops = [], []
    for i in sorted(ids, key=e.__getitem__):
        jobs.append(i)
        if weight(jobs) > e[i]:
            j = max(jobs, key=lambda j: (w[j], j))
            drops.append(j)
            jobs.remove(j)
    yield "deadline", (tuple(drops), tuple(jobs), weight(jobs))
    charge = 6
    unmet = []
    for x in load:
        charge = min(9, charge + 3) - x
        unmet.append(max(0, -charge))
        charge = max(0, charge)
    yield "battery", (sum(unmet), tuple(t for t in DAY if unmet[t]), charge)
    layers = []
    rest = set(ids)
    while rest:
        outer = rest - set.union(*(inside[i] for i in rest))
        layers.append(indices(outer))
        rest -= outer
    yield (
        "stack",
        (tuple(layers), tuple(map(weight, layers)), max(map(len, layers), default=0)),
    )


def cases():
    for rows in samples():
        for name, result in reports(rows):
            yield "slot_" + name, rows.copy(), result

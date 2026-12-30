"""Greenhouse schedule reference computations."""

from itertools import combinations, permutations, product
from random import Random

B, D = range(5), range(7)
G = list(product(B, D))


def samples():
    yield []
    yield [(4, 6, 5)]
    yield [(2, 3, 1)] * 9
    yield [(i % 5, i % 7, 1 + i % 5) for i in range(9)]
    yield [(b, d, 2) for b, d in product(range(3), repeat=2)]
    yield [(0, 0, 3), (0, 6, 4), (4, 0, 3), (4, 6, 4), (2, 3, 1)]
    rng = Random(43152)
    for n in list(range(1, 10)) * 2 + [8, 9]:
        yield [(rng.choice(B), rng.choice(D), rng.randint(1, 5)) for _ in range(n)]


def ordered(xs):
    return tuple(sorted(xs))


def dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def opt(pairs):
    scores = list(pairs)
    if not scores:
        return 0, 0, ()
    value = max(x for x, _ in scores)
    wins = [s for x, s in scores if x == value]
    return value, len(wins), min(wins)


def reports(rows):
    ids = range(len(rows))
    b, d, u = ([r[j] for r in rows] for j in range(3))
    c = list(zip(b, d))

    def total(s):
        return sum(u[i] for i in s)

    Y = {g: total(i for i in ids if c[i] == g) for g in G}
    A = [g for g in G if Y[g]]

    def score(gs):
        return sum(Y[g] for g in gs)

    S = [s for n in range(len(rows) + 1) for s in combinations(ids, n)]

    def units(s):
        return [sum(u[i] for i in s if b[i] == k) for k in B]

    def delta(i, j):
        return dist(c[i], c[j])

    yield (
        "trellis",
        opt(
            (total(s), s)
            for s in S
            if len({b[i] for i in s}) == len({d[i] for i in s}) == len(s)
        ),
    )

    v, n, p = opt(
        (len(s), s)
        for s in S
        if all(b[i] != b[j] or abs(d[i] - d[j]) >= 3 for i, j in combinations(s, 2))
    )
    yield "dormancy", (v, n, total(p))

    f = [
        s
        for s in S
        if s and total(s) % 7 == 0 and sum((-1) ** b[i] * u[i] for i in s) == 0
    ]
    v, _, p = opt((total(s), s) for s in f)
    yield "blend", (len(f), v, p)

    v, n, p = opt(
        (-abs(sum(u) - 2 * total(s)), s) for s in S if abs(len(rows) - 2 * len(s)) <= 1
    )
    yield "pallet", (-v, n, p)

    f = [s for s in S if total(s) <= 12 and max(units(s)) <= 4]
    v = max(map(total, f))
    sets = [set(s) for s in f if total(s) == v]
    both = set.intersection(*sets)
    yield "quota", (v, ordered(both), ordered(set.union(*sets) - both))

    paths = [tuple(sorted(s, key=d.__getitem__)) for s in S]
    yield (
        "rotation",
        opt(
            (total(p), p)
            for p in paths
            if all(d[i] < d[j] and abs(b[i] - b[j]) == 1 for i, j in zip(p, p[1:]))
        ),
    )

    dom = [
        {
            j
            for j in ids
            if b[i] <= b[j] and d[i] <= d[j] and u[i] >= u[j] and rows[i] != rows[j]
        }
        for i in ids
    ]
    rem = set(ids)
    layers = []
    while rem:
        top = rem - set.union(*(dom[i] for i in rem))
        layers.append(ordered(top))
        rem -= top
    yield (
        "prune",
        (
            tuple(layers),
            tuple(map(total, layers)),
            tuple(i for i in ids if len(dom[i]) >= 2),
        ),
    )

    rects = {}
    for a, x in G:
        for z, y in G:
            if a <= z and x <= y:
                rects[a, x, z, y] = [
                    (i, j) for i in range(a, z + 1) for j in range(x, y + 1)
                ]
    solid = [r for r, g in rects.items() if all(Y[t] for t in g)]
    v, _, p = opt((len(rects[r]), r) for r in solid)
    yield "plots", (len(solid), v, p)
    yield (
        "fence",
        opt(
            (score(g) - len(g), r)
            for r, g in rects.items()
            if r[2] - r[0] + r[3] - r[1] <= 4
        ),
    )

    def walks(p):
        if len(p) == 7:
            yield p
        else:
            for k in B:
                if not p or abs(k - p[-1]) <= 1:
                    yield from walks(p + (k,))

    yield "walk", opt((score(zip(p, D)), p) for p in walks(()))
    yield (
        "spray",
        opt(
            (score(t for t in A if min(dist(t, g) for g in pair) <= 1), pair)
            for pair in combinations(G, 2)
        ),
    )

    v, n, p = opt(
        (-sum(Y[t] * min(dist(t, g) for g in pair) for t in A), pair)
        for pair in combinations(A, 2)
    )
    yield "hubs", (-v, n, p)

    def components(cells, adj):
        rest = set(cells)
        out = []
        while rest:
            found = {min(rest)}
            while True:
                nxt = {x for x in rest - found if any(adj(x, y) for y in found)}
                if not nxt:
                    break
                found.update(nxt)
            rest -= found
            out.append(ordered(found))
        return tuple(out)

    E = [(x, y) for x, y in combinations(A, 2) if dist(x, y) == 1]
    cc = components(A, lambda x, y: dist(x, y) == 1)
    yield "islands", (cc, tuple(map(score, cc)), 4 * len(A) - 2 * len(E))

    comp = {x: {x} for x in A}
    links = []
    for x, y in sorted(combinations(A, 2), key=lambda p: dist(*p)):
        if y not in comp[x]:
            links.append((x, y))
            merged = comp[x] | comp[y]
            for t in merged:
                comp[t] = merged
    ls = [dist(*p) for p in links]
    yield "pipe", (tuple(links), sum(ls), max(ls, default=0))

    wave = {x for x in A if Y[x] >= 4}
    rest = set(A)
    waves = []
    while wave:
        waves.append(ordered(wave))
        rest -= wave
        wave = {x for x in rest if any(dist(x, y) <= 2 for y in wave)}
    yield "blight", (tuple(waves), ordered(rest), score(rest))

    m = {g: Y[g] + sum(dist(g, t) == 1 for t in c) for g in G}
    yield (
        "mulch",
        (
            tuple(sum(m[i, j] for j in D) for i in B),
            tuple(g for g in G if m[g] == max(m.values())),
            sum(m[g] > 0 and not Y[g] for g in G),
        ),
    )

    m = Y.copy()
    steps = 0
    while max(m.values()) >= 4:
        g = next(x for x in G if m[x] >= 4)
        m[g] -= 4
        steps += 1
        for t in G:
            m[t] += int(dist(t, g) == 1)
    yield (
        "compost",
        (steps, sum(u) - sum(m.values()), tuple(tuple(m[i, j] for j in D) for i in B)),
    )

    losses = {g: score(x for x in A if x[0] == g[0] or x[1] == g[1]) for g in G}
    v = min(filter(bool, losses.values()), default=0)
    p = tuple(g for g in G if v and losses[g] == v)
    yield (
        "storm",
        (v, p, tuple(i for i in ids if all(b[i] != k and d[i] != t for k, t in p))),
    )

    def covers():
        for mask in range(32):
            bs = tuple(i for i in B if mask >> i & 1)
            ds = ordered({j for i, j in A if i not in bs})
            yield -2 * len(bs) - len(ds), (bs, ds)

    v, n, p = opt(covers())
    yield "shade", (-v, n, p)

    U = units(ids)
    blocks = {
        (i, j): (sum(U[: i + 1]), sum(U[i + 1 : j + 1]), sum(U[j + 1 :]))
        for i, j in combinations(range(4), 2)
    }
    spread = {p: max(t) - min(t) for p, t in blocks.items()}
    low = min(spread.values())
    wins = tuple(p for p in blocks if spread[p] == low)
    yield "hedge", (low, wins, blocks[wins[0]])

    costs = tuple(sum(u[i] * abs((d[i] + t) % 7 - b[i]) for i in ids) for t in D)
    yield (
        "cycle",
        (
            costs,
            tuple(t for t in D if costs[t] == min(costs)),
            min(set(costs) - {min(costs)}, default=0),
        ),
    )

    v, n, p = opt(
        (-sum(abs(Y[x, t] - Y[y, t]) for x, y in zip(p, p[1:]) for t in D), p)
        for p in permutations(B)
    )
    yield "rows", (-v, n, p)

    angles = {
        g: [
            (x, y)
            for x in A
            for y in A
            if x != g != y and x[0] == g[0] and y[1] == g[1]
        ]
        for g in A
    }
    cnt = tuple(map(len, angles.values()))
    yield (
        "pivot",
        (
            cnt,
            tuple(g for g in A if len(angles[g]) == max(cnt)),
            sum(Y[g] * Y[x] * Y[y] for g in A for x, y in angles[g]),
        ),
    )

    pairs = tuple(
        (x, y) for x, y in combinations(A, 2) if x[0] + y[0] == 4 and x[1] + y[1] == 6
    )
    v = sum(min(Y[x], Y[y]) for x, y in pairs)
    yield "mirror", (pairs, v, sum(u) - 2 * v)

    rim = (
        [(0, t) for t in D]
        + [(k, 6) for k in range(1, 5)]
        + [(4, t) for t in reversed(range(6))]
        + [(k, 0) for k in (3, 2, 1)]
    )
    gaps = [next((j for j in range(20) if Y[rim[(i + j) % 20]]), 20) for i in range(20)]
    yield (
        "border",
        (
            tuple(g for g, n in zip(rim, gaps) if n == max(gaps) and n),
            max(gaps),
            score(rim),
        ),
    )

    used = []
    for x in c:
        used.append(
            min((g for g in G if g not in used), key=lambda g: (dist(x, g), g[1], g[0]))
        )
    yield (
        "dibble",
        (
            tuple(used),
            sum(u[i] * dist(c[i], used[i]) for i in ids),
            tuple(i for i in ids if used[i] != c[i]),
        ),
    )

    keep = []
    blocked = [-1] * len(rows)
    for i in sorted(ids, key=lambda i: -u[i]):
        blocked[i] = next((j for j in keep if delta(i, j) <= 2), -1)
        if blocked[i] < 0:
            keep.append(i)
    yield "thinning", (tuple(keep), tuple(blocked), sum(u) - total(keep))

    route = []
    x = (0, 0)
    length = cost = 0
    while len(route) < len(rows):
        i = min(
            (j for j in ids if j not in route), key=lambda j: (dist(x, c[j]), -u[j], j)
        )
        length += dist(x, c[i])
        cost += length * u[i]
        route.append(i)
        x = c[i]
    yield "cart", (tuple(route), length + dist(x, (0, 0)), cost)

    trays = []
    for i in sorted(ids, key=lambda j: -u[j]):
        j = min(
            (
                k
                for k, t in enumerate(trays)
                if total(t) + u[i] <= 7 and all(b[r] != b[i] for r in t)
            ),
            key=lambda k: -total(trays[k]),
            default=len(trays),
        )
        if j == len(trays):
            trays.append([])
        trays[j].append(i)
    free = tuple(7 - total(t) for t in trays)
    yield "tray", (tuple(map(ordered, trays)), free, free.count(0))

    rem = u.copy()
    done = [-1] * len(rows)
    history = []
    for t in D:
        picks = []
        for _ in range(3):
            i = min(
                (j for j in ids if d[j] <= t and rem[j]),
                key=lambda j: (-rem[j], b[j], j),
                default=None,
            )
            if i is None:
                break
            picks.append(i)
            rem[i] -= 1
            if not rem[i]:
                done[i] = t
        history.append(tuple(picks))
    yield "drip", (tuple(history), tuple(rem), tuple(done))

    free = [0, 0]
    loc = [0, 0]
    workers = [0] * len(rows)
    starts = workers.copy()
    for i in sorted(ids, key=d.__getitem__):
        t, k = min((max(d[i], free[k] + abs(loc[k] - b[i])), k) for k in (0, 1))
        free[k] = t + u[i]
        loc[k] = b[i]
        workers[i] = k
        starts[i] = t
    yield "crew", (tuple(workers), tuple(starts), max(free))

    z = sum(u)
    nums = [14 * x for x in U]
    give = [x // (z or 1) for x in nums]
    bonus = (
        tuple(sorted(B, key=lambda k: -(nums[k] % z))[: 14 - sum(give)]) if z else ()
    )
    for k in bonus:
        give[k] += 1
    yield (
        "nursery",
        (tuple(give), bonus, max(abs(z * x - y) for x, y in zip(give, nums))),
    )

    ways = [(0, 1, ())] + [(99, 0, ()) for _ in range(15)]
    for i, w in enumerate(u):
        for a in range(w, 16):
            length, count, path = ways[a - w]
            old, hits, first = ways[a]
            if length + 1 < old:
                ways[a] = (length + 1, count, path + (i,))
            elif length + 1 == old:
                ways[a] = (old, hits + count, min(first, path + (i,)))
    yield (
        "tokens",
        (
            tuple(v if n else -1 for v, n, _ in ways[1:]),
            tuple(n for _, n, _ in ways[1:]),
            ways[-1][2],
        ),
    )

    h = [0] * 5
    log = []
    hi = 0
    for t, k in product(D, B):
        h[k] = max(0, h[k] + Y[k, t] - 2)
        hi = max(hi, h[k])
        if h[k] >= 4:
            log.append((t, k))
            h[k] = 0
    yield "alarms", (tuple(log), tuple(h), hi)

    def groups(skip):
        return components(set(ids) - {skip}, lambda i, j: b[i] == b[j] or d[i] == d[j])

    gs = groups(None)
    sizes = tuple(len(groups(i)) for i in ids)
    yield "links", (gs, tuple(i for i in ids if sizes[i] > len(gs)), sizes)

    ptr = tuple(
        min(
            set(ids) - {i}, key=lambda j: (delta(i, j), abs(u[i] - u[j]), j), default=-1
        )
        for i in ids
    )
    loops = []
    for i in ids:
        path = [i]
        j = ptr[i]
        while j >= 0 and j not in path:
            path.append(j)
            j = ptr[j]
        if j == i == min(path):
            loops.append(tuple(path))
    yield "echo", (ptr, tuple(loops), ordered(set(ids).difference(*loops)))

    def match(rest):
        if not rest:
            yield 0, ()
            return
        i, *tail = rest
        yield from match(tail)
        for j in tail:
            if d[i] == d[j] and b[i] != b[j]:
                for v, p in match([k for k in tail if k != j]):
                    yield v + u[i] * u[j], ((i, j),) + p

    yield "crossbreed", opt(match(ids))
    yield (
        "stairs",
        opt(
            (len(s), s)
            for s in S
            if all(u[i] < u[j] and (b[i] - b[j]) % 2 for i, j in zip(s, s[1:]))
        ),
    )
    yield (
        "fold",
        opt(
            (total(s), s)
            for s in S
            if all(b[i] == b[j] for i, j in zip(s, reversed(s)))
        ),
    )

    inv = [(i, j) for i, j in combinations(ids, 2) if d[i] > d[j]]
    yield (
        "inversions",
        (
            tuple(sum(x == i for x, y in inv) for i in ids),
            sum(u[i] * u[j] for i, j in inv),
            ordered(set(ids).difference(*inv)),
        ),
    )

    splits = [
        s
        for s in S
        if (not ids or s and s[0] == 0)
        and all(sum(u[x:y]) <= 7 for x, y in zip(s, s[1:] + (len(rows),)))
    ]
    v, n, p = opt((-len(s), s[1:] + (len(rows),) if s else ()) for s in splits)
    yield "cuts", (-v, n, p)

    f = [(i, j + 1) for i in ids for j in ids if i <= j and set(b[i : j + 1]) == set(b)]
    v = min((j - i for i, j in f), default=0)
    q = tuple((i, j) for i, j in f if j - i == v)
    yield "window", (v, q, max((sum(u[i:j]) for i, j in q), default=0))

    L = len(rows)
    steps = tuple(
        next((k for k in range(1, L) if u[(i + k) % L] > u[i]), 0) for i in ids
    )
    to = tuple((i + steps[i]) % L if steps[i] else -1 for i in ids)
    yield "resow", (to, steps, tuple(i for i in ids if to.count(i) > 1))

    bundles = [(i,) for i in ids]
    built = []
    while len(bundles) > 1:
        x, y, *bundles = sorted(bundles, key=lambda t: (total(t), t))
        built.append(ordered(x + y))
        bundles.append(built[-1])
    yield (
        "merge",
        (
            tuple(built),
            sum(map(total, built)),
            tuple(sum(i in p for p in built) for i in ids),
        ),
    )

    cache = []
    hits = []
    ev = []
    for i, k in enumerate(b):
        if k in cache:
            hits.append(i)
            cache.remove(k)
        elif len(cache) == 3:
            ev.append(cache.pop())
        cache.insert(0, k)
    yield "soil", (tuple(hits), tuple(ev), sum(u) - total(hits))

    ring = list(ids)
    seq = []
    k = 0
    while ring:
        k = (k + u[ring[k]] - 1) % len(ring)
        seq.append(ring.pop(k))
        k %= len(ring) or 1
    yield "lottery", (tuple(seq), total(seq[::2]), seq[-1] if seq else -1)
    yield (
        "pollen",
        opt(
            (
                abs((b[j] - b[i]) * (d[k] - d[i]) - (b[k] - b[i]) * (d[j] - d[i])),
                (i, j, k),
            )
            for i, j, k in combinations(ids, 3)
        ),
    )

    def net(a, z):
        s = [i for i in ids if a <= d[i] <= z]
        return total(s) - 3 * (z - a + 1) - len({b[i] for i in s})

    yield "rent", opt((net(a, z), (a, z)) for a in D for z in D if a <= z)

    f = [
        s
        for n in range(6)
        for s in combinations(B, n)
        if all((U[k] + sum(abs(k - j) <= 1 for j in s)) % 2 == 0 for k in B)
    ]
    v, n, p = opt((-len(s), s) for s in f)
    yield "valves", (-v if n else -1, n, p)

    reach = [{i} for i in ids]
    cnt = [1] * len(rows)
    for i in sorted(ids, key=d.__getitem__, reverse=True):
        for j in ids:
            if d[i] < d[j] and abs(b[i] - b[j]) <= 1 and u[i] >= u[j]:
                cnt[i] += cnt[j]
                reach[i] |= reach[j]
    yield (
        "cuttings",
        (tuple(cnt), sum(cnt), tuple(i for i in ids if all(i in g for g in reach))),
    )


def cases():
    for rows in samples():
        for name, result in reports(rows):
            yield "group_" + name, rows.copy(), result

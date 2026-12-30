"""Independent theater ticketing reports."""

from functools import cache
from itertools import combinations, permutations, product
from math import factorial
from random import Random

R = range(4)
C = range(8)


def samples():
    yield []
    yield [(6, 3, 9, 2)]
    yield [(1, 0, 1, 0)] * 8
    yield [(6, 2, 9, i % 4) for i in C]
    yield [(i + 1, i % 4, 8 - i, (i + 2) % 4) for i in range(6)]
    yield [(2, 1, 3, 0), (3, 2, 2, 1), (4, 3, 2, 2), (1, 0, 6, 3), (5, 1, 4, 2)]
    yield [(2, 0, 4, 0), (4, 0, 2, 0), (1, 1, 5, 1), (1, 1, 5, 1), (2, 0, 4, 0)]
    rng = Random(7520017)
    for n in list(range(1, 9)) * 2 + [6, 7, 8]:
        yield [
            (rng.randint(1, 6), rng.choice(R), rng.randint(1, 9), rng.choice(R))
            for _ in range(n)
        ]


def ordered(xs):
    return tuple(sorted(xs))


def best(pairs):
    top = None
    count = 0
    chosen = ()
    for val, p in pairs:
        if top is None or val > top:
            top = val
            count = 1
            chosen = p
        elif val == top:
            count += 1
            chosen = min(chosen, p)
    return top or 0, count, chosen


def reports(rows):
    n = len(rows)
    ids = range(n)
    s, r, b, c = ([row[k] for row in rows] for k in range(4))
    v = [x * y for x, y in zip(s, b)]

    def size(p):
        return sum(s[i] for i in p)

    def value(p):
        return sum(v[i] for i in p)

    clubs = [tuple(i for i in ids if c[i] == j) for j in R]
    pref = [tuple(i for i in ids if r[i] == j) for j in R]
    subs = [p for k in range(n + 1) for p in combinations(ids, k)]
    pairs = list(combinations(ids, 2))

    positions = [(-1, -1)] * n
    lo = [0] * 4
    hi = [8] * 4
    right = [False] * 4
    for i in sorted(ids, key=lambda j: -b[j]):
        k = r[i]
        if hi[k] - lo[k] < s[i]:
            continue
        if right[k]:
            hi[k] -= s[i]
            start = hi[k]
        else:
            start = lo[k]
            lo[k] += s[i]
        positions[i] = (k, start)
        right[k] = not right[k]
    yield (
        "aisles",
        (
            tuple(positions),
            tuple(y - x for x, y in zip(lo, hi)),
            value(i for i in ids if positions[i][0] < 0),
        ),
    )

    grid = [[-1] * 8 for _ in R]
    seats = []
    penalty = 0
    for i in ids:
        options = [
            (10 * abs(k - r[i]) + abs(2 * a + s[i] - 8), k, a)
            for k in R
            for a in range(9 - s[i])
            if max(grid[k][a : a + s[i]]) < 0
        ]
        if not options:
            seats.append((-1, -1))
            continue
        cost, k, a = min(options)
        penalty += cost
        grid[k][a : a + s[i]] = [i] * s[i]
        seats.append((k, a))
    yield "center", (tuple(seats), penalty, tuple(i for i in ids if seats[i][0] < 0))

    free = [8] * 4
    parts = []
    for i in ids:
        a = [0] * 4
        for t in R:
            k = (r[i] + t) % 4
            a[k] = min(free[k], s[i] - sum(a))
            free[k] -= a[k]
        parts.append(tuple(a))
    yield (
        "spill",
        (
            tuple(parts),
            tuple(i for i in ids if sum(x > 0 for x in parts[i]) > 1),
            sum(sum(parts[i]) * b[i] for i in ids),
        ),
    )

    def booths(i, p):
        if i == n:
            yield -len(p), p
            return
        for j, t in enumerate(p):
            if size(t) + s[i] <= 8 and len({c[k] for k in t + (i,)}) <= 2:
                yield from booths(i + 1, p[:j] + (t + (i,),) + p[j + 1 :])
        yield from booths(i + 1, p + ((i,),))

    v0, h, p = best(booths(0, ()))
    yield "booths", (-v0, h, p)

    def layouts(t):
        slack = 8 - size(t) - max(0, len(t) - 1)
        return factorial(slack + len(t)) // factorial(slack) if slack >= 0 else 0

    counts = tuple(map(layouts, pref))
    ways = 1
    for x in counts:
        ways *= x
    yield (
        "buffers",
        (
            counts,
            ways,
            tuple(
                i
                for i in ids
                if not ways
                and all(layouts(tuple(j for j in t if j != i)) for t in pref)
            ),
        ),
    )

    x, h, p = best(
        (-size(i for i in ids if (r[i] < 2) != (i in g)), g)
        for g in subs
        if max(size(g), sum(s) - size(g)) <= 16
    )
    yield "balcony", (-x if h else -1, h, p)

    def upgrades():
        for t in subs:
            if any(r[i] == 0 for i in t):
                continue
            loads = [0] * 4
            for i in ids:
                loads[r[i] - (i in t)] += s[i]
            if max(loads) <= 8:
                yield value(t), t

    yield "upgrade", best(upgrades())

    def excess(a, z):
        return sum(max(0, size(i for i in t if a <= i < z) - 8) ** 2 for t in pref)

    x, h, p = best(
        (-(excess(0, a) + excess(a, z) + excess(z, n)), (a, z))
        for a, z in combinations(range(1, n), 2)
    )
    yield "shows", (-x, h, p)
    yield (
        "signs",
        best(
            (
                sum(
                    size(i for i in clubs[k] if r[i] == j) - max(0, size(clubs[k]) - 8)
                    for j, k in enumerate(p)
                ),
                p,
            )
            for p in permutations(R)
        ),
    )

    floors = [tuple(i for i in t for _ in range(s[i]))[:8] for t in pref]
    last = [0] * n
    rounds = [0] * 4
    for t in floors:
        for a in (t[:4], t[4:][::-1]):
            for j, i in enumerate(a):
                last[i] = max(last[i], j + 1)
                rounds[j] += 1
    yield (
        "doors",
        (
            tuple(last),
            tuple(filter(bool, rounds)),
            tuple(i for i in ids if 0 < floors[r[i]].count(i) < s[i]),
        ),
    )
    yield (
        "wings",
        best(
            (value(g), g)
            for g in subs
            if size(g) + sum(c[i] != c[j] for i, j in zip(g, g[1:])) <= 8
        ),
    )

    blocked = [0] * n
    cols = set()
    for k, t in enumerate(floors):
        for a, i in enumerate(t):
            if any(len(q) > a and s[q[a]] > s[i] for q in floors[:k]):
                blocked[i] += 1
                cols.add(a)
    yield (
        "curtain",
        (
            tuple(blocked),
            tuple(i for i in ids if blocked[i] and blocked[i] == floors[r[i]].count(i)),
            len(cols),
        ),
    )

    sold = []
    for price in range(1, 10):
        g = []
        for i in ids:
            if b[i] >= price and size(g) + s[i] <= 12:
                g.append(i)
        sold.append(tuple(g))
    revenues = tuple((k + 1) * size(g) for k, g in enumerate(sold))
    prices = tuple(i + 1 for i, x in enumerate(revenues) if x == max(revenues))
    yield "uniform", (revenues, prices, sold[prices[-1] - 1])

    feasible = [g for g in subs if size(g) <= 10]
    top, _, win = best((value(g), g) for g in feasible)
    charges = tuple(
        max(value(g) for g in feasible if i not in g) - top + v[i] if i in win else 0
        for i in ids
    )
    yield "externality", (win, charges, top - sum(charges))

    prices = [3] * 4
    free = [8] * 4
    spent = []
    low = []
    for i, k in enumerate(r):
        if free[k] >= s[i] and prices[k] <= b[i]:
            spent.append(s[i] * prices[k])
            free[k] -= s[i]
            prices[k] = min(9, prices[k] + 2)
        else:
            if free[k] >= s[i]:
                low.append(i)
            spent.append(0)
            prices[k] = max(1, prices[k] - 1)
    yield "reprice", (tuple(spent), tuple(prices), tuple(low))

    sold = [0] * 4
    spent = []
    for i, k in enumerate(c):
        free = (sold[k] + s[i]) // 4 - sold[k] // 4
        cost = (s[i] - free) * b[i]
        sold[k] += s[i]
        spent.append(cost - 5 * (cost >= 20))
    yield "promos", (tuple(spent), tuple(x // 4 for x in sold), sum(v) - sum(spent))

    def valid(g):
        bank = [0] * 4
        for i, k in enumerate(c):
            bank[k] += -3 if i in g else s[i]
            if bank[k] < 0:
                return False
        return True

    yield "credit", best((sum(v[i] // 2 for i in g), g) for g in subs if valid(g))

    def plans(i):
        if i == n:
            yield 0, ()
            return
        for k in range(1, min(n - i, 3) + 1):
            if k == 3 and len(set(c[i : i + 3])) < 3:
                continue
            discount = (
                0
                if k == 1
                else min(b[i : i + 2]) * min(s[i : i + 2])
                if k == 2
                else min(v[i : i + 3])
            )
            for cost, p in plans(i + k):
                yield discount + cost, (k,) + p

    x, h, p = best(plans(0))
    yield "bundle", (sum(v) - x, h, p)

    blocks = [(i,) for i in ids]
    while True:
        for j, (x, y) in enumerate(zip(blocks, blocks[1:])):
            if value(x) * size(y) > value(y) * size(x):
                blocks[j : j + 2] = [x + y]
                break
        else:
            break
    yield (
        "bargain",
        (tuple(blocks), tuple(map(value, blocks)), tuple(map(size, blocks))),
    )

    def fee(x):
        return min(30, x) // 5 + max(0, x - 30) // 3

    def tax(skip):
        return tuple(fee(value(set(t) - set(skip))) for t in clubs)

    fees = tax(())
    savings = tuple(sum(fees) - sum(tax((i,))) for i in ids)
    yield (
        "revenue",
        (
            fees,
            savings,
            tuple(
                (i, j)
                for i, j in pairs
                if sum(fees) - sum(tax((i, j))) > savings[i] + savings[j]
            ),
        ),
    )

    one, two = 3, 2
    paid = []
    change = []
    for i, x in enumerate(v):
        need = (-x) % 5
        z = min(two, need // 2)
        y = need - 2 * z
        if y <= one:
            one -= y
            two -= z
            paid.append(i)
            change.append((y, z))
        else:
            change.append((0, 0))
    yield "cashier", (tuple(paid), tuple(change), sum(v) - value(paid))
    yield (
        "vouchers",
        best(
            (sum(x * y for x, y in zip(a, b)), a)
            for a in product(*(range(1 + x // 2) for x in s))
            if sum(a) == 4 and all(sum(a[i] for i in t) <= 2 for t in clubs)
        ),
    )

    families = {}
    for g in subs:
        families.setdefault(value(g), []).append(g)
    most = min(families, key=lambda x: (-len(families[x]), x))
    yield (
        "lot",
        (
            ordered(x for x in families if len(families[x]) > 1),
            next(x for x in range(1, sum(v) + 2) if x not in families),
            ordered(families[most]),
        ),
    )

    wins = {p for p in subs if 2 * size(p) > sum(s) and len({c[i] for i in p}) >= 2}
    critical = {
        g: tuple(i for i in g if tuple(j for j in g if i != j) not in wins)
        for g in wins
    }
    yield (
        "pledge",
        (
            len(wins),
            tuple(sum(i in a for a in critical.values()) for i in ids),
            ordered(g for g in wins if critical[g] == g),
        ),
    )

    q = list(ids)
    left = s.copy()
    done = []
    when = [0] * n
    turn = wait = 0
    while q:
        i = q.pop(0)
        turn += 1
        take = min(left[i], 2)
        left[i] -= take
        wait += turn * take
        if left[i]:
            q.append(i)
        else:
            done.append(i)
            when[i] = turn
    yield "marshal", (tuple(done), tuple(when), wait)

    t = 0
    served = []
    starts = [-1] * n
    while t < n or any(i not in served and t <= i + b[i] for i in ids):
        g = [i for i in ids if i not in served and i <= t <= i + b[i]]
        if not g:
            t += 1
            continue
        i = min(g, key=lambda j: -s[j])
        starts[i] = t
        served.append(i)
        t += s[i]
    yield "patience", (tuple(served), tuple(starts), sum(v) - value(served))

    rem = s.copy()
    history = []
    finish = [0] * n
    switch = 0
    for t in range(sum(s)):
        i = min((j for j in ids if j <= t and rem[j]), key=lambda j: (rem[j], -b[j], j))
        if history and history[-1] != i and rem[history[-1]]:
            switch += 1
        history.append(i)
        rem[i] -= 1
        if not rem[i]:
            finish[i] = t + 1
    yield "kiosk", (tuple(history), tuple(finish), switch)

    loads = [0] * 4
    seen = []
    history = []
    while len(seen) < n:
        choices = [
            next(i for i in g if i not in seen) for g in clubs if set(g) - set(seen)
        ]
        i = min(choices, key=lambda j: (loads[c[j]], -b[j], c[j]))
        seen.append(i)
        loads[c[i]] += s[i]
        history.append(tuple(loads))
    yield (
        "delegate",
        (
            tuple(seen),
            tuple(history),
            max((max(g) - min(g) for g in history), default=0),
        ),
    )

    reach = {tuple(ids)}
    for _ in range(4):
        reach.update(
            {p[:j] + (p[j + 1], p[j]) + p[j + 2 :] for p in reach for j in range(n - 1)}
        )
    yield (
        "ladder",
        best((sum(v[i] * (n - k) for k, i in enumerate(p)), p) for p in reach),
    )

    def interleave(p):
        if len(p) == n:
            yield p
            return
        for k, t in enumerate(clubs):
            if p and c[p[-1]] == k:
                continue
            i = next((j for j in t if j not in p), None)
            if i is not None:
                yield from interleave(p + (i,))

    orders = list(interleave(()))
    x, _, p = best((-sum(abs(i - j) for j, i in enumerate(a)), a) for a in orders)
    yield "separate", (len(orders), -x, p)

    def edge(i, j):
        return abs(b[i] - b[j]) if c[i] != c[j] else -s[i] - s[j]

    @cache
    def tour(i, remaining):
        if not remaining:
            return (edge(i, 0) if n > 1 else 0), 1, ()
        choices = []
        for j in remaining:
            x, h, p = tour(j, tuple(k for k in remaining if k != j))
            choices.append((x + edge(i, j), h, (j,) + p))
        top = max(x for x, _, _ in choices)
        return (
            top,
            sum(h for x, h, _ in choices if x == top),
            min(p for x, _, p in choices if x == top),
        )

    x, h, p = tour(0, tuple(ids)[1:])
    yield "roundtable", (x, h, (0,) + p if n else ())

    beats = [
        {j for j in ids if (s[i] > s[j]) + (b[i] > b[j]) + (r[i] < r[j]) >= 2}
        for i in ids
    ]
    loops = tuple(
        g
        for g in combinations(ids, 3)
        if all(len(beats[i].intersection(g)) == 1 for i in g)
    )
    reach = [t | {i} for i, t in enumerate(beats)]
    for k in ids:
        for t in reach:
            if k in t:
                t.update(reach[k])
    yield (
        "priority",
        (tuple(map(len, beats)), loops, tuple(i for i in ids if len(reach[i]) == n)),
    )

    power = v.copy()
    line = list(ids)
    rounds = []
    while len(line) > 1:
        new = []
        for k in range(0, len(line), 2):
            match = sorted(line[k : k + 2], key=lambda i: (-power[i], i))
            i = match[0]
            if len(match) > 1:
                power[i] -= power[match[1]] // 2
            new.append(i)
        rounds.append(tuple(new))
        line = new
    yield "champion", (tuple(rounds), line[0] if n else -1, power[line[0]] if n else 0)

    def disagreement(p):
        return sum(
            s[i]
            for i in ids
            for x, y in combinations(p, 2)
            if (abs(x - r[i]), x) > (abs(y - r[i]), y)
        )

    x, h, p = best((-disagreement(p), p) for p in permutations(R))
    yield "consensus", (-x, h, p)

    joined = []
    depth = []
    for seed in ids:
        g = {seed}
        steps = 0
        while True:
            new = {
                i
                for i in ids
                if i not in g and b[i] <= size(j for j in g if c[j] != c[i])
            }
            if not new:
                break
            g.update(new)
            steps += 1
        joined.append(size(g))
        depth.append(steps)
    yield (
        "invite",
        (tuple(joined), tuple(i for i in ids if joined[i] == sum(s)), tuple(depth)),
    )

    adj = [{j for j in ids if c[j] != c[i] and abs(b[i] - b[j]) <= 3} for i in ids]
    panels = ordered(
        g
        for g in subs
        if all(j in adj[i] for i, j in combinations(g, 2))
        and not any(set(g) <= adj[j] for j in ids)
    )
    yield (
        "panel",
        (
            panels,
            max(map(value, panels)),
            tuple(i for i in ids if all(i in g for g in panels)),
        ),
    )

    costs = [-1] * n
    counts = [0] * n
    todo = set(ids)
    if n:
        costs[0] = 0
        counts[0] = 1
    while todo:
        i = min((j for j in todo if costs[j] >= 0), key=costs.__getitem__, default=None)
        if i is None:
            break
        todo.remove(i)
        for j in todo:
            if r[j] != r[i] and c[j] != c[i]:
                continue
            alt = costs[i] + 1 + abs(s[i] - s[j])
            if costs[j] < 0 or costs[j] > alt:
                costs[j] = alt
                counts[j] = counts[i]
            elif costs[j] == alt:
                counts[j] += counts[i]
    yield "introductions", (tuple(costs), tuple(counts), ordered(todo))

    offers = []
    held = {}
    left = [i for i in ids if c[i] % 2 == 0]
    right = set(ids) - set(left)
    while True:
        i = next(
            (
                i
                for i in left
                if i not in held.values() and any((i, j) not in offers for j in right)
            ),
            None,
        )
        if i is None:
            break
        j = min(
            (j for j in right if (i, j) not in offers),
            key=lambda j: (abs(s[i] - s[j]), -b[j], j),
        )
        offers.append((i, j))
        held[j] = min((i, held.get(j, i)), key=lambda k: (abs(r[j] - r[k]), -s[k], k))
    yield (
        "mates",
        (
            ordered((i, j) for j, i in held.items()),
            tuple(offers),
            ordered(set(ids) - set(held) - set(held.values())),
        ),
    )

    @cache
    def escort(a, z):
        if a >= z:
            return [(0, ())]
        out = list(escort(a + 1, z))
        for j in range(a + 1, z):
            if c[j] != c[a] and s[j] + s[a] <= 8:
                for x, p in escort(a + 1, j):
                    for y, q in escort(j + 1, z):
                        out.append((x + y + s[a] + s[j], ((a, j),) + p + q))
        return out

    yield "escort", best(escort(0, n))

    bal = [size(clubs[k]) - size(pref[k]) for k in R]
    raw = tuple(bal)
    settled = []
    while max(bal):
        i = max(R, key=bal.__getitem__)
        j = min(R, key=bal.__getitem__)
        x = min(bal[i], -bal[j])
        settled.append((i, j, x))
        bal[i] -= x
        bal[j] += x
    yield (
        "transfers",
        (
            raw,
            tuple(settled),
            size(i for i in ids if c[i] != r[i]) - sum(x for _, _, x in settled),
        ),
    )

    def color(p, k):
        i = len(p)
        if i == n:
            yield -k, p
            return
        for x in range(k + 1):
            if all(
                y != x or (c[i] != c[j] and abs(r[i] - r[j]) != 1)
                for j, y in enumerate(p)
            ):
                yield from color(p + (x,), max(k, x + 1))

    x, h, p = best(color((), 0))
    yield "wristbands", (-x, h, p)

    lead = max(R, key=lambda k: size(clubs[k]))

    @cache
    def remix(used):
        a = sum(used)
        if a == n:
            return 0, 1, ()
        costs = []
        for k, t in enumerate(clubs):
            if used[k] == len(t) or (not a and k != lead):
                continue
            i = t[used[k]]
            x, h, p = remix(used[:k] + (used[k] + 1,) + used[k + 1 :])
            costs.append((x + (v[i] if i != a else 0), h, (i,) + p))
        low = min(x for x, _, _ in costs)
        return (
            low,
            sum(h for x, h, _ in costs if x == low),
            min(p for x, _, p in costs if x == low),
        )

    yield "remix", remix((0, 0, 0, 0))

    lengths = {}
    for i, j in pairs:
        z = 0
        while i + z < j and j + z < n and c[i + z] == c[j + z]:
            z += 1
        lengths[i, j] = z
    m = max(lengths.values(), default=0)
    q = tuple(p for p in pairs if lengths[p] == m and m)
    yield "echoes", (m, q, ordered({tuple(c[i : i + m]) for i, j in q}))

    @cache
    def align(i, j):
        if i == n and j == n:
            return 0, 1, ()
        opts = []
        for op, a, z in ((0, 1, 0), (1, 0, 1), (2, 1, 1)):
            if i + a <= n and j + z <= n:
                x, h, p = align(i + a, j + z)
                opts.append((x + (abs(c[i] - r[j]) if op == 2 else 2), h, (op,) + p))
        low = min(x for x, _, _ in opts)
        return (
            low,
            sum(h for x, h, _ in opts if x == low),
            min(p for x, _, p in opts if x == low),
        )

    yield "proof", align(0, 0)

    st = []
    out = []
    peak = 0
    for i in ids:
        if st and c[st[-1]] == c[i] and (s[st[-1]] + s[i]) % 2 == 0:
            out.append((st.pop(), i))
        else:
            st.append(i)
        peak = max(peak, size(st))
    yield "duplicates", (tuple(out), tuple(st), peak)

    def schedules(a):
        yield 0, ()
        for i, j in pairs:
            if i >= a and c[i] != c[j] and b[i] < b[j]:
                for x, p in schedules(j + 1):
                    yield x + (b[j] - b[i]) * min(s[i], s[j]), ((i, j),) + p

    yield "brokers", best(schedules(0))

    quotes = []
    for i in ids:
        quotes.append(
            min(
                x
                for x in b[: i + 1]
                if 2 * size(j for j in range(i + 1) if b[j] <= x) >= sum(s[: i + 1])
            )
        )
    yield (
        "bidbook",
        (
            tuple(quotes),
            sum(abs(x - y) for x, y in zip(quotes, quotes[1:])),
            tuple(i for i in ids if quotes[i] > max(quotes[:i], default=0)),
        ),
    )

    def overload(p):
        return sum(max(0, size(i for i in ids if p[i] == k) - 8) for k in R)

    gains = {}
    for i, j in pairs:
        moved = r.copy()
        moved[i], moved[j] = moved[j], moved[i]
        gains[i, j] = overload(r) - overload(moved)
    x = max(gains.values(), default=0)
    q = tuple(p for p in pairs if gains[p] == x)
    yield "swaps", (x, q, tuple(i for i in ids if q and all(i in p for p in q)))

    offers = b.copy()
    paid = [0] * n
    winners = []
    while any(offers) and len(winners) < 16:
        i = max(ids, key=offers.__getitem__)
        paid[i] += max((offers[j] for j in ids if j != i), default=0)
        winners.append(i)
        offers[i] -= 1
        if winners.count(i) == s[i]:
            offers[i] = 0
    yield (
        "auction",
        (
            tuple(winners),
            tuple(paid),
            tuple(i for i in ids if winners.count(i) == s[i]),
        ),
    )

    @cache
    def game(a, z):
        if a == z:
            return 0, 1, ()
        options = []
        for i in {a, z - 1}:
            x, h, p = game(a + (i == a), z - (i != a))
            options.append((v[i] - x, h, (i,) + p))
        score = max(x for x, _, _ in options)
        return (
            score,
            sum(h for x, h, _ in options if x == score),
            min(p for x, _, p in options if x == score),
        )

    yield "rivals", game(0, n)


def cases():
    for rows in samples():
        for name, result in reports(rows):
            yield "group_" + name, rows.copy(), result

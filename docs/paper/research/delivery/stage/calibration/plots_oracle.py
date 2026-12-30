"""Reference answers for greenhouse allotments."""

from itertools import combinations as pairs, product, permutations
from collections import Counter
from random import Random
from functools import cache


def layouts():
    yield from [
        [],
        ["X"],
        ["0"],
        ["3"],
        ["0123"],
        ["2", "X", "1", "0"],
        ["XX", "XX"],
        ["13", "31"],
        ["00", "00"],
        ["012", "123", "232"],
        ["1X1", "X2X", "1X1"],
        ["333", "303", "333"],
        ["111", "111", "111"],
        ["1030", "02X2", "0310"],
        ["3XX", "123", "X32", "0X1"],
        ["0132", "3201", "1023", "2310"],
        ["0X20", "1230", "223X", "X301"],
        ["01X1", "X230", "13X0", "3X02"],
        ["3010", "0000", "0000", "0103"],
        ["001", "22X", "001"],
        ["2121", "1212"],
        ["01", "12", "23", "30"],
        ["303", "X0X", "303"],
        ["332", "022", "113"],
        ["13X", "X20", "130"],
    ]
    rng = Random(3841)
    for h, w in ((3, 4), (4, 3), (4, 4)):
        for alphabet in ("00123X", "0123XX"):
            yield ["".join(rng.choice(alphabet) for _ in range(w)) for _ in range(h)]


def rank(scores, best=max):
    v = best(scores.values(), default=0)
    ties = sorted(k for k in scores if scores[k] == v)
    return v, len(ties), ties[0] if ties else ()


def answers(rows):
    h = len(rows)
    w = len(rows[0]) if rows else 0
    R, C = range(h), range(w)
    A = dict(((i, j), int(rows[i][j])) for i, j in product(R, C) if rows[i][j] != "X")
    P = set(A)

    def dist(p, q):
        return sum(abs(i - j) for i, j in zip(p, q))

    def val(s):
        return sum(A[p] for p in s)

    def order(s):
        return tuple(sorted(s))

    N = {p: {q for q in P if dist(p, q) == 1} for p in P}
    rim = {(i, j) for i, j in P if i in (0, h - 1) or j in (0, w - 1)}
    E = [(p, q) for p, q in pairs(A, 2) if q in N[p]]

    def groups(points, links=N):
        left = set(points)
        while left:
            g = {left.pop()}
            stack = list(g)
            while stack:
                new = links[stack.pop()] & left
                g.update(new)
                left -= new
                stack.extend(new)
            yield g

    def reach(p, links):
        seen = {p}
        stack = [p]
        while stack:
            new = links[stack.pop()] - seen
            seen.update(new)
            stack.extend(new)
        return seen

    def walk(path, n):
        if len(path) == n:
            yield path
        else:
            for q in N[path[-1]] - set(path):
                yield from walk(path + (q,), n)

    def trails(n):
        for p in P:
            yield from walk((p,), n)

    def path_edges(s):
        return zip(s, s[1:])

    def gap(p, q):
        return abs(A[p] - A[q])

    def subsets(s):
        for n in range(len(s) + 1):
            yield from pairs(sorted(s), n)

    down = {p: {q for q in N[p] if A[q] < A[p]} for p in P}
    yield "runoff", rank({p: val(reach(p, down)) for p in P})

    def sink(p):
        while down[p]:
            p = min(down[p], key=lambda q: (A[q], q))
        return p

    yield "basin", rank(Counter(map(sink, P)))

    def connected(s):
        return sum(len(g) * (len(g) - 1) // 2 for g in groups(s))

    yield (
        "dam",
        rank({p: connected(P) - connected(P - {p}) - len(reach(p, N)) + 1 for p in P}),
    )
    sluices = {}
    for p, q in E:
        g = reach(p, N | {p: N[p] - {q}, q: N[q] - {p}})
        sluices[p, q] = val(g) * val(reach(p, N) - g)
    yield "sluice", rank(sluices)
    flat = {p: {q for q in N[p] if not gap(p, q)} for p in P}
    patches = list(groups(P, flat))
    yield (
        "terrace",
        rank(
            {
                order(g): sum(len(N[p] - g) for p in g)
                for g in patches
                if all(A[p] >= A[q] for p in g for q in N[p])
            }
        ),
    )
    levels = {}
    for t in range(4):
        for g in groups(p for p in P if A[p] <= t):
            if g & rim:
                for p in g:
                    levels.setdefault(p, t)
    yield (
        "spill",
        (
            sum(v - A[p] for p, v in levels.items()),
            order(P - levels.keys()),
            order(p for p, v in levels.items() if v > A[p]),
        ),
    )
    levels = []
    for t in range(4):
        wet = {p for p in P if A[p] <= t}
        gs = list(groups(wet))
        levels.append(
            (
                len(gs),
                max(map(len, gs), default=0),
                sum(sum(bool(N[p] & g) for g in gs) > 1 for p in P - wet),
            )
        )
    yield "flood", tuple(levels)

    def render(a):
        return tuple("".join(str(a.get((i, j), "X")) for j in C) for i in R)

    a = A.copy()
    rounds = []
    while changed := {p for p in P if 0 < a[p] <= sum(a[q] < a[p] for q in N[p])}:
        rounds.append(len(changed))
        for p in changed:
            a[p] -= 1
    yield "drought", (tuple(rounds), render(a), sum(a.values()))
    a = A.copy()
    rounds = []
    while changed := {
        p: max(a[q] for q in N[p])
        for p in P
        if not a[p] and sum(a[q] > 0 for q in N[p]) >= 2
    }:
        rounds.append(order(changed))
        a.update(changed)
    yield "pollen", (render(a), tuple(rounds), sum(a.values()) - val(P))
    seen = {}
    a = A.copy()
    while render(a) not in seen:
        seen[render(a)] = len(seen)
        a = {p: (a[p] + int(any(a[p] == a[q] for q in N[p]))) % 4 for p in P}
    k = seen[render(a)]
    yield "mildew", (k, len(seen) - k, render(a))
    six = list(trails(6))
    yield (
        "ribbon",
        rank(
            {
                s: sum(gap(p, q) for p, q in path_edges(s))
                for s in six
                if all(
                    (A[p] - A[q]) * (A[q] - A[r]) < 0
                    for p, q, r in zip(s, s[1:], s[2:])
                )
            }
        ),
    )
    yield (
        "loop",
        rank(
            {
                s: val(s)
                for s in six
                if s[0] == min(s) and s[1] < s[-1] and s[0] in N[s[-1]]
            }
        ),
    )

    def chain(s):
        yield s
        for q in N[s[-1]] - set(s):
            if A[q] == (A[s[-1]] + 1) % 4:
                yield from chain(s + (q,))

    yield "ladder", rank({s: len(s) for p in P for s in chain((p,))})

    def turns(s):
        return sum(
            dist(p, r) != 2 or (p[0] != r[0] and p[1] != r[1]) for p, r in zip(s, s[2:])
        )

    yield (
        "bend",
        rank(
            {
                s: sum(gap(p, q) ** 2 for p, q in path_edges(s))
                for s in trails(5)
                if turns(s) == 2
            },
            min,
        ),
    )
    paths = (
        [s for s in trails(h + w - 1) if s[0] == (0, 0) and s[-1] == (h - 1, w - 1)]
        if P
        else []
    )
    yield (
        "crossing",
        rank(
            {
                s: turns(s) + sum(max(0, A[q] - A[p]) for p, q in path_edges(s))
                for s in paths
            },
            min,
        ),
    )
    yield (
        "braid",
        rank(
            {
                order((s, t)): val(set(s + t))
                for s, t in pairs(paths, 2)
                if set(s[1:-1]).isdisjoint(t)
            },
        ),
    )
    far = {}
    for p in P:
        ways = {p: 1}
        visited = {p}
        while nxt := Counter(q for x in ways for q in N[x] - visited):
            ways = {q: sum(ways.get(x, 0) for x in N[q]) for q in nxt}
            visited.update(nxt)
        far[p] = sum(ways.values())
    yield "trailhead", rank(far)
    costs = {
        (p, q): 0 if p == q else 1 + gap(p, q) if q in N[p] else 999
        for p, q in product(P, repeat=2)
    }
    for k in P:
        for p, q in product(P, repeat=2):
            costs[p, q] = min(costs[p, q], costs[p, k] + costs[k, q])
    pump = {
        (a, b): sum(min(costs[a, p], costs[b, p]) for p in P) for a, b in pairs(A, 2)
    }
    yield "pump", rank({k: v for k, v in pump.items() if v < 999}, min)
    forest = {p: {p} for p in P}
    chosen = []
    for p, q in sorted(E, key=lambda e: (gap(*e), e)):
        if q not in forest[p]:
            chosen.append((p, q))
            g = forest[p] | forest[q]
            for x in g:
                forest[x] = g
    yield "hose", (sum(gap(*e) for e in chosen), tuple(chosen), len(P) - len(chosen))
    from math import prod

    yield (
        "graft",
        rank(
            {
                s: prod(1 + gap(*e) for e in s)
                for s in pairs(E, 3)
                if len(set(sum(s, ()))) == 6
            }
        ),
    )

    def select():
        shade = {}
        mulch = {}
        compost = {}
        nursery = {}
        pruning = {}
        todo = {p for p in P if A[p]}
        needed = {p for p in P if A[p] == 3}
        # Incremental bit masks track induced edges and coverage.
        pts = list(A)
        bits = {p: 1 << i for i, p in enumerate(pts)}
        near = [sum(bits[q] for q in N[p]) for p in pts]
        target = sum(bits[p] for p in todo)
        must = sum(bits[p] for p in needed)

        def visit(i, m, links, cover, total, s):
            if not links:
                shade[s] = total
            if cover & target == target and len(s) + total <= limit[0]:
                limit[0] = len(s) + total
                mulch[s] = limit[0]
            if (
                s
                and links >= len(s) - 1
                and (
                    links == len(s) - 1
                    or (m & must == must and 4 * len(s) - total <= limit[1])
                )
            ):
                g = m & -m
                scan = g
                while scan:
                    b = scan & -scan
                    more = near[b.bit_length() - 1] & m & ~g
                    scan = scan ^ b | more
                    g |= more
                if g == m:
                    if m & must == must:
                        nursery[s] = 4 * len(s) - total
                        limit[1] = min(limit[1], nursery[s])
                    if links == len(s) - 1:
                        pruning[s] = sum(
                            A[p]
                            for p in s
                            if (near[bits[p].bit_length() - 1] & m).bit_count() == 1
                        )
            for j in range(i, len(pts)):
                p = pts[j]
                visit(
                    j + 1,
                    m | bits[p],
                    links + (near[j] & m).bit_count(),
                    cover | near[j] | bits[p],
                    total + A[p],
                    s + (p,),
                )

        limit = [999, 999]
        visit(0, 0, 0, 0, 0, ())
        for n in range(min(h, w) + 1):
            for rs in pairs(R, n):
                for cs in permutations(C, n):
                    s = tuple(zip(rs, cs))
                    if set(s) <= P:
                        compost[s] = val(s) - sum(i > j for i, j in pairs(cs, 2))
        return (
            rank(shade),
            rank(mulch, min),
            rank(compost),
            rank(nursery, min),
            rank(pruning),
        )

    yield from zip(("shade", "mulch", "compost", "nursery", "pruning"), select())
    counts = Counter({0: 1})
    for a in A.values():
        if a:
            counts.update({k + a: v for k, v in counts.items()})
    yield (
        "seeds",
        (
            tuple(counts[i] for i in range(val(P) + 1)),
            next(i for i in range(1, val(P) + 2) if not counts[i]),
            max(range(1, val(P) + 1), key=counts.__getitem__, default=0),
        ),
    )
    src = [p for p in A if A[p] == 1]
    dst = [p for p in A if A[p] == 2]

    @cache
    def assign(i, left):
        if not left:
            return 0, 1, ()
        vals = []
        for q in left:
            cost, count, path = assign(i + 1, left - {q})
            vals.append((cost + dist(src[i], q) ** 2, count, (q,) + path))
        least = min(vals)[0]
        return (
            least,
            sum(n for c, n, s in vals if c == least),
            min(s for c, n, s in vals if c == least),
        )

    yield (
        "transplant",
        assign(0, frozenset(dst)) if len(src) == len(dst) else (0, 0, ()),
    )

    def area(a, b, c):
        return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))

    yield (
        "orchard",
        rank(
            {
                s: area(*s) * val(s)
                for s in pairs(A, 3)
                if area(*s)
                and all(
                    sum(area(p, q, x) for p, q in pairs(s, 2)) > area(*s)
                    for x in P - set(s)
                )
            }
        ),
    )
    from math import gcd

    lines = {tuple(p for p in A if not area(p, a, b)) for a, b in pairs(A, 2)}
    yield (
        "trellis",
        rank(
            {
                s: val(s) + len(s) - 1 - gcd(*(i - j for i, j in zip(s[0], s[-1])))
                for s in lines
                if len(s) >= 3
            }
        ),
    )
    balls = {}
    for p in P:
        for t in range(1, min(h, w)):
            outer = {q for q in P if dist(p, q) == t}
            inside = {q for q in P if dist(p, q) < t}
            if len(outer | inside) == 1 + 2 * t * (t + 1):
                balls[p, t] = val(outer) - val(inside)
    yield "diamond", rank(balls)
    rect = {}
    for a, b in product(A, repeat=2):
        i, j = a
        x, y = b
        if i <= x and j <= y:
            s = set(product(range(i, x + 1), range(j, y + 1)))
            if s <= P:
                rect[a, b] = s
    yield (
        "blend",
        rank(
            {
                k: len(s)
                for k, s in rect.items()
                if len(c := Counter(A[p] for p in s)) >= 2 and len(set(c.values())) == 1
            }
        ),
    )
    yield (
        "panes",
        rank(
            {
                (k, other): len(rect[k]) + len(rect[other])
                for k, other in pairs(sorted(rect), 2)
                if rect[k].isdisjoint(rect[other]) and val(rect[k]) == val(rect[other])
            }
        ),
    )
    plans = {}
    for k, s in rect.items():
        (a, b), (x, y) = k
        if a < x and b < y:
            for t in pairs(range(4), x - a + 1):
                plans[k, t] = sum(abs(A[i, j] - t[i - a]) for i, j in s)
    yield "grafting", rank(plans, min)
    yield (
        "mirror",
        rank(
            {
                k: len(s)
                for k, s in rect.items()
                if len({A[p] for p in s}) > 1
                and all(
                    A[p] == A[q] for p, q in zip(sorted(s), sorted(s, reverse=True))
                )
            }
        ),
    )

    def quadrants(r, c):
        t = Counter()
        for (i, j), v in A.items():
            t[2 * (i > r) + (j > c)] += v
        return sum(abs(t[x] - t[y]) for x, y in pairs(range(4), 2))

    yield (
        "channels",
        rank(
            {(r, c): quadrants(r, c) for r, c in product(range(h - 1), range(w - 1))},
            min,
        ),
    )
    yield (
        "stripes",
        rank(
            {
                (r, c): len(r) + len(c)
                for r, c in product(subsets(R), subsets(C))
                if all((v + (i in r) + (j in c)) % 2 == 0 for (i, j), v in A.items())
            },
            min,
        ),
    )
    yield (
        "weave",
        rank(
            {
                s: sum(
                    abs(A.get((i, c), 5) - A.get((j, c), 5))
                    for i, j in path_edges(s)
                    for c in C
                )
                for s in permutations(R)
            },
            min,
        ),
    )
    yield (
        "valve",
        rank(
            {
                t: sum(
                    2 if A.get((i, j)) else -3
                    for i, n in enumerate(t)
                    for j in range(n)
                )
                for t in product(range(w + 1), repeat=h)
                if all(x >= y for x, y in path_edges(t))
            }
        ),
    )

    def penalty(t):
        cols = list(zip(*(s[-n:] + s[:-n] for s, n in zip(rows, t))))
        return sum(("0" in c and "3" in c) + ("X" in c) for c in cols)

    yield "vents", rank({t: penalty(t) for t in product(C, repeat=h)}, min)
    a = A.copy()
    swaps = Counter()
    rounds = []
    while True:
        count = 0
        for p, q in E:
            if a[p] > a[q]:
                a[p], a[q] = a[q], a[p]
                swaps.update((p, q))
                count += 1
        if not count:
            break
        rounds.append(count)
    yield (
        "sorting",
        (tuple(rounds), render(a), order(p for p in swaps if swaps[p] >= 2)),
    )
    a = A.copy()
    log = []
    while E:
        p, q = min(E, key=lambda e: (-abs(a[e[0]] - a[e[1]]), e))
        if a[p] < a[q]:
            p, q = q, p
        if a[p] - a[q] < 2:
            break
        a[p] -= 1
        a[q] += 1
        log.append((p, q))
    yield "balancing", (tuple(log), render(a), len(log) + 1)
    a = A.copy()
    log = []
    travel = 0
    while any(a.values()):
        g = min(
            groups(
                {p for p in P if a[p]},
                {p: {q for q in N[p] if a[p] == a[q]} for p in P},
            ),
            key=lambda g: (-sum(a[p] for p in g), min(g)),
        )
        log.append((min(g), sum(a[p] for p in g)))
        a.update(dict.fromkeys(g, 0))
        for c in C:
            to = h - 1
            for i in reversed(R):
                if (i, c) not in P:
                    to = i - 1
                elif a[i, c]:
                    travel += to - i
                    a[to, c], a[i, c] = a[i, c], a[to, c]
                    to -= 1
    yield "harvest", (tuple(log), sum(n * n for p, n in log), travel)
    seq = tuple(A)
    slices = [seq[i:j] for i, j in pairs(range(len(seq) + 1), 2)]
    yield (
        "blendstock",
        rank({(s[0], s[-1]): val(s) for s in slices if val(s[::2]) == val(s[1::2])}),
    )
    scores = {}
    for i, j in pairs(range(1, len(seq)), 2):
        values = val(seq[:i]), val(seq[i:j]), val(seq[j:])
        scores[seq[i], seq[j]] = max(values) - min(values)
    yield "silo", rank(scores, min)

    @cache
    def split(i):
        if i == len(seq):
            return 0, 1, ()
        choices = []
        for j in range(i + 1, len(seq) + 1):
            t = list(map(A.get, seq[i:j]))
            if t == t[::-1]:
                n, count, path = split(j)
                choices.append((n + 1, count, (seq[j - 1],) + path))
        least = min(choices)[0]
        return (
            least,
            sum(c for n, c, s in choices if n == least),
            min(s for n, c, s in choices if n == least),
        )

    yield "labels", split(0)
    arr = list(seq)
    log = []
    i = wrap = 0
    skip = 2
    while arr:
        t, i = divmod(i + skip, len(arr))
        wrap += t
        p = arr.pop(i)
        log.append(p)
        skip = A[p]
        if arr:
            i %= len(arr)
    yield "tagging", (tuple(log), tuple(map(A.get, log)), wrap)

    def extend(s):
        yield s
        for p in seq:
            if not s or (p > s[-1] and p[1] > s[-1][1] and gap(p, s[-1])):
                yield from extend(s + (p,))

    yield "sampler", rank({s: val(s) for s in extend(())})
    stack = []
    log = []
    high = 0
    for v in A.values():
        stack.append(v)
        high = max(high, len(stack))
        n = 0
        while len(stack) > 1 and stack[-1] == stack[-2]:
            v = stack.pop()
            stack[-1] += v + 1
            n += 1
        log.append(n)
    yield "potting", (tuple(stack), tuple(log), high)
    echoes = {}
    for s, t in pairs(slices, 2):
        if (
            len(s) == len(t)
            and s[-1] < t[0]
            and all(A[p] == A[q] for p, q in zip(s, reversed(t)))
        ):
            echoes[s[0], t[0]] = len(s)
    yield "echoes", rank(echoes)
    items = [a for a in A.values() if a]

    @cache
    def bins(loads):
        if sum(loads) == sum(items):
            return len(loads), 1, ()
        i = 0
        n = sum(loads)
        while n:
            n -= items[i]
            i += 1
        options = []
        for j, x in enumerate(loads + (0,)):
            if x + items[i] <= 4:
                size, c, s = bins(loads[:j] + (x + items[i],) + loads[j + 1 :])
                options.append((size, c, (j,) + s))
        least = min(options)[0]
        return (
            least,
            sum(c for a, c, s in options if a == least),
            min(s for a, c, s in options if a == least),
        )

    yield "bins", bins(())


def cases():
    for rows in layouts():
        for name, result in answers(rows):
            yield "plot_" + name, rows.copy(), result

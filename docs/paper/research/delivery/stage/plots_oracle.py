"""Reference answers for theater seating."""

from collections import Counter
from functools import cache
from itertools import combinations, product, permutations
from random import Random


def layouts():
    yield from [
        [],
        ["X"],
        ["."],
        ["B"],
        ["C.BA"],
        ["A", "B", ".", "C"],
        ["X.X", "XXX"],
        ["AB", "CC"],
        ["..", ".."],
        ["AB.", "..C", "CAA"],
        ["B.B", ".X.", "B.B"],
        ["ABC", "C.A", "BCA"],
        ["AAA", "ABA", "AAA"],
        [".X..", "BA.A", ".BC."],
        ["C.X", "CAB", ".CA", "XB."],
        ["A..C", "B.X.", ".CA.", "A.BC"],
        ["X.B.", "C.CA", "A.XX", "..AB"],
        ["BCBA", "X.X.", ".A.B", "CAC."],
        ["C..A", "..X.", "....", "B..C"],
        ["..A", "BBC", "..A"],
        ["BABA", "ABAB"],
        [".A", "B.", "CC", "AB"],
        ["ACA", "XBX", "ACA"],
        ["CBC", "A..", "BCA"],
        ["AAX", "XBB", "CC."],
        ["...."] * 3,
        ["....", "A..A", "B..B", "C..C"],
        ["XAX", ".BC", "X.X"],
    ]
    yield from [
        ["ABC", "ABC"],
        ["AABC", "BC.."],
        ["C.C", "X.X"],
        ["C..C", ".XX.", "...."],
    ]
    rng = Random(63129)
    for h, w in ((3, 4), (4, 3), (4, 4), (3, 3)):
        yield ["".join(rng.choice("...XXABC") for _ in range(w)) for _ in range(h)]


def opt(scores, best=max):
    value = best(scores.values(), default=0)
    winners = [k for k, v in scores.items() if v == value]
    return value, len(winners), min(winners, default=())


def ordered(s):
    return tuple(sorted(s))


def subsets(s):
    for n in range(len(s) + 1):
        yield from combinations(sorted(s), n)


def answers(rows):
    h = len(rows)
    w = len(rows[0]) if rows else 0
    R, C = range(h), range(w)
    allcells = set(product(R, C))
    seats = {(i, j) for i, j in allcells if rows[i][j] != "X"}
    D = {(i, j) for i, j in seats if rows[i][j] == "."}
    A = {(i, j): rows[i][j] for i, j in sorted(seats - D)}
    P = set(A)
    types = "ABC"
    wt = {p: types.index(A[p]) + 1 for p in P}

    def weight(s):
        return sum(wt[p] for p in s)

    def dist(p, q):
        return abs(p[0] - q[0]) + abs(p[1] - q[1])

    def add(p, d):
        return p[0] + d[0], p[1] + d[1]

    def render(a):
        return tuple(
            "".join(a.get((i, j), "." if (i, j) in seats else "X") for j in C)
            for i in R
        )

    def ray(p, d):
        while (p := add(p, d)) in seats:
            yield p

    dirs = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    diag = [(-1, 1), (1, 1), (1, -1), (-1, -1)]

    def see(p, d):
        return next((q for q in ray(p, d) if q in P), None)

    N = {p: {add(p, d) for d in dirs} & seats for p in seats}
    G = {p: {see(p, d) for d in dirs} - {None} for p in P}
    edges = [(p, q) for p, q in combinations(A, 2) if q in G[p]]
    colors = {}
    while len(colors) < len(P):

        def used(p):
            return {colors[q] for q in G[p] if q in colors}

        p = min(P - colors.keys(), key=lambda p: (-len(used(p)), -len(G[p]), p))
        colors[p] = min(set(range(1, 6)) - used(p))
    n = max(colors.values(), default=0)
    yield (
        "bands",
        (
            tuple(colors.items()),
            n,
            tuple(weight(p for p in A if colors[p] == i) for i in range(1, n + 1)),
        ),
    )
    DG = {p: {q for q in G[p] if (wt[q] - wt[p]) % 3 != 2} for p in P}

    def reachable(p, graph):
        seen = {p}
        stack = [p]
        while stack:
            nxt = graph[stack.pop()] - seen
            seen.update(nxt)
            stack.extend(nxt)
        return seen

    can = {p: reachable(p, DG) for p in P}
    groups = {ordered(q for q in can[p] if p in can[q]) for p in P}
    yield (
        "whisper",
        (
            ordered(groups),
            sum(not any(set(g) & DG[p] for p in P - set(g)) for g in groups),
            weight(q for q in P if all(q in can[p] for p in P)),
        ),
    )
    core = {}
    for k in range(5):
        alive = P.copy()
        while drop := {p for p in alive if len(G[p] & alive) < k}:
            alive -= drop
        core.update(dict.fromkeys(alive, k))
    yield (
        "encore",
        (
            tuple(core[p] for p in A),
            tuple(weight(p for p in P if core[p] == i) for i in range(5)),
            tuple((p, q) for p, q in edges if core[p] != core[q]),
        ),
    )
    before = {p: {q for q in G[p] if q < p} for p in P}

    @cache
    def call(left):
        if not left:
            return 1, (), 1
        count = limited = 0
        last = ()
        for p in left:
            if left & before[p]:
                continue
            ways, path, good = call(left - {p})
            count += ways
            last = max(last, (p,) + path)
            if A[p] != "C" or all(A[q] != "A" for q in left):
                limited += good
        return count, last, limited

    yield "calls", call(frozenset(P))
    yield (
        "intercom",
        opt(
            {
                ordered((s, ordered(P - set(s)))): sum(
                    wt[p] * wt[q] for p, q in edges if (p in s) != (q in s)
                )
                for s in subsets(P)
            }
        ),
    )

    @cache
    def cover(left):
        if not left:
            return 0, {()}
        best = 999
        opts = set()
        p = min(left)
        for q in G[p]:
            n, ways = cover(left - {p, q})
            n += dist(p, q)
            if n < best:
                best, opts = n, set()
            if n == best:
                opts.update(ordered(s + (ordered((p, q)),)) for s in ways)
        return best, opts

    n, choices = cover(frozenset(P))
    yield "captions", (n, len(choices), min(choices)) if choices else (0, 0, ())
    near = {p: G[p] | {p} | {x for q in G[p] for x in G[q]} for p in P}
    yield (
        "spotlight",
        opt(
            {
                s: weight(s)
                for s in subsets(P)
                if s and all(q in near[p] for p, q in combinations(s, 2))
            }
        ),
    )
    prefs = {p: sorted(D, key=lambda q: (dist(p, q), q), reverse=True) for p in P}
    retained = {}
    evicted = set()
    log = []
    while todo := {p for p in P - set(retained.values()) if prefs[p]}:
        log.append(len(todo))
        offers = {q: [p] for q, p in retained.items()}
        for p in todo:
            offers.setdefault(prefs[p].pop(), []).append(p)
        for q, ps in offers.items():
            new = min(ps, key=lambda p: (-wt[p], dist(p, q), p))
            if q in retained and retained[q] != new:
                evicted.add(retained[q])
            retained[q] = new
    yield (
        "partners",
        (ordered((p, q) for q, p in retained.items()), tuple(log), ordered(evicted)),
    )
    bags = {p: {p} for p in P}
    counts = []
    while counts[-2:] != [0, 0]:
        new = {
            p: bags[p]
            | {
                m
                for q in G[p]
                if (wt[p] + wt[q]) % 2 == (len(counts) + 1) % 2
                for m in bags[q]
            }
            for p in P
        }
        counts.append(sum(len(new[p] - bags[p]) for p in P))
        bags = new
    yield (
        "broadcast",
        (
            tuple(counts),
            tuple(len(bags[p]) for p in A),
            ordered(p for p in P if bags[p] == P),
        ),
    )
    pointer = {p: min(G[p], key=lambda q: (-wt[q], q), default=p) for p in P}
    cycles = set()
    delays = []
    for p in A:
        path = []
        while p not in path:
            path.append(p)
            p = pointer[p]
        i = path.index(p)
        delays.append(i)
        cycle = path[i:]
        j = cycle.index(min(cycle))
        cycles.add(tuple(cycle[j:] + cycle[:j]))
    yield (
        "costumes",
        (ordered(cycles), tuple(delays), weight(p for p, d in zip(A, delays) if d)),
    )
    visible = {q: {see(q, d) for d in dirs + diag} - {None} for q in D}
    yield (
        "ushers",
        opt(
            {
                s: len(s)
                for s in subsets(D)
                if set().union(*(visible[q] for q in s)) == P
            },
            min,
        ),
    )
    conflict = {p: {q for d in dirs + diag for q in ray(p, d)} & D for p in D}
    yield (
        "tripods",
        opt(
            {
                s: sum(len(visible[p]) for p in s)
                for s in subsets(D)
                if all(q not in conflict[p] for p, q in combinations(s, 2))
            }
        ),
    )

    def square(s):
        d = sorted((a - c) ** 2 + (b - d) ** 2 for (a, b), (c, d) in combinations(s, 2))
        return d[0] if d[0] == d[3] and d[4] == d[5] == 2 * d[0] else 0

    yield (
        "quartet",
        opt(
            {
                s: square(s) * weight(s)
                for s in combinations(A, 4)
                if len({A[p] for p in s}) == 3 and square(s)
            }
        ),
    )
    blocks = {
        (r, c): {(i, j) for i, j in P if i < r and abs(c - j) * 2 <= r - i}
        for r, c in A
    }
    yield (
        "obstruction",
        (
            tuple(map(len, blocks.values())),
            ordered(p for p in P if all(wt[q] < wt[p] for q in blocks[p])),
            sum(bool(blocks[p] & blocks[q]) for p, q in combinations(P, 2)),
        ),
    )
    projection = {}
    for r, c in P:
        for x in range(2 * c - r, 2 * c + r + 1):
            projection.setdefault(x, set()).add((r, c))
    runs = []
    for x in sorted(projection):
        if runs and x == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], x)
        else:
            runs.append((x, x))
    yield (
        "projection",
        (
            ordered((x, weight(s)) for x, s in projection.items()),
            tuple(runs),
            sum(len({A[p] for p in s}) == 3 for s in projection.values()),
        ),
    )
    rays = {}
    loops = 0
    for q, i in product(D, range(4)):
        p = add(q, dirs[i])
        j = i
        seen = set()
        while p in seats and (p, j) not in seen:
            seen.add((p, j))
            j = (j + {"A": 1, "B": -1, "C": 2, None: 0}[A.get(p)]) % 4
            p = add(p, dirs[j])
        loops += int(p in seats)
        rays[q, i] = len(seen)
    high = max(rays.values(), default=0)
    yield "reflections", (loops, high, ordered(k for k in rays if rays[k] == high))
    wings = {}
    for axis, size in enumerate((h, w)):
        for i in range(2 * size - 1):
            left = {p for p in P if 2 * p[axis] < i}
            right = {p for p in P if 2 * p[axis] > i}
            if left and right:
                wings[axis, i] = abs(weight(left) - weight(right)) + 2 * weight(
                    P - left - right
                )
    yield "wings", opt(wings, min)

    def inversions(p):
        s = sorted(P - {p}, key=lambda q: (dist(p, q), q))
        return sum(wt[x] > wt[y] for x, y in combinations(s, 2))

    yield "applause", opt({p: inversions(p) for p in P})

    def side(p, q, x):
        return (q[0] - p[0]) * (x[1] - p[1]) - (q[1] - p[1]) * (x[0] - p[0])

    def crosses(s, t):
        return (
            side(*s, t[0]) * side(*s, t[1]) < 0 and side(*t, s[0]) * side(*t, s[1]) < 0
        )

    yield (
        "rails",
        opt(
            {
                (s, t): dist(*s) * dist(*t)
                for s, t in combinations(combinations(A, 2), 2)
                if crosses(s, t)
            }
        ),
    )
    paths = [(p,) for p in D if p[0] == 0]
    reached = set()
    while paths and not (routes := [s for s in paths if s[-1][0] == h - 1]):
        reached.update(s[-1] for s in paths)
        paths = [s + (q,) for s in paths for q in (N[s[-1]] & D) - reached]
    yield (
        "passage",
        (
            len(routes[0]) - 1,
            len(routes),
            min(routes),
            ordered(set.intersection(*(set(s) for s in routes))),
        )
        if paths
        else (0, 0, (), ()),
    )
    tiles = {
        s
        for s in combinations(sorted(D), 3)
        if all(max(p[i] for p in s) - min(p[i] for p in s) == 1 for i in (0, 1))
    }

    @cache
    def tile(left):
        if not left:
            return 0, 1, ()
        p = min(left)
        opts = []
        for t in tiles | {(p,)}:
            if p in t and set(t) <= left:
                n, c, path = tile(left - set(t))
                opts.append((n + (len(t) == 1), c, (t,) + path))
        m = min(opts)[0]
        return (
            m,
            sum(c for n, c, s in opts if n == m),
            min(s for n, c, s in opts if n == m),
        )

    yield "parties", tile(frozenset(D))
    bulb = {}
    for s in subsets(seats):
        lights = P.copy()
        for p in s:
            lights ^= N[p] | {p}
        if not lights:
            bulb[s] = len(s)
    yield "bulbs", opt(bulb, min)
    counters = {}
    for n in range(2, 5):
        for v in product(range(1, 4), repeat=n):
            if sum(v) != 4:
                continue
            for s in combinations(sorted(D), n):
                plan = tuple(zip(s, v))
                counters[plan] = sum(
                    wt[p] * max((a for q, a in plan if q in N[p]), default=0) for p in P
                )
    yield "counters", opt(counters)
    yield (
        "credits",
        opt(
            {
                s: len(D & set().union(*(N[p] for p in s)))
                - sum(p in s and q in s for p, q in edges)
                for s in subsets(P)
                if weight(s) <= 6 and all(sum(A[p] == t for p in s) <= 2 for t in types)
            }
        ),
    )
    word = "".join(A.values())
    rotations = {}
    for s in permutations(types):
        target = ("".join(s) * len(P))[: len(P)]
        if Counter(target) != Counter(word):
            continue
        line = list(word)
        n = 0
        for t in target:
            i = line.index(t)
            n += i
            line.pop(i)
        rotations["".join(s)] = n
    yield "parade", opt(rotations, min)
    freq = Counter("".join(s) for s in combinations(word, 3))
    yield "names", opt({"".join(t): freq["".join(t)] for t in permutations(types)})
    strings = {""}
    for t in word:
        strings |= {s + t for s in strings}
    absent = next(
        "".join(s)
        for n in range(1, len(word) + 2)
        for s in product(types, repeat=n)
        if "".join(s) not in strings
    )
    yield (
        "lines",
        (
            len(strings) - 1,
            tuple(sum(len(s) == i for s in strings) for i in range(1, len(word) + 1)),
            absent,
        ),
    )
    second = {""}
    for p in sorted(P, key=lambda p: p[::-1]):
        second |= {s + A[p] for s in second}
    yield "duet", opt({s: len(s) for s in strings & second})

    @cache
    def words(a, b, c):
        if a + b + c == 0:
            return ("",)
        v = (a, b, c)
        return tuple(
            t + s
            for i, t in enumerate(types)
            if v[i]
            for s in words(*(n - (i == j) for j, n in enumerate(v)))
        )

    choices = words(*(word.count(t) for t in types))
    k = choices.index(word)
    yield "lexicon", (k, len(choices), choices[(k + 1) % len(choices)])
    rhythm = {}
    for s in product(*("AB" if t == "C" else t for t in word)):
        totals = [s[:i].count("A") * 2 - i for i in range(len(s) + 1)]
        if min(totals) == totals[-1] == 0:
            rhythm["".join(s)] = max(totals)
    yield "rhythm", opt(rhythm, min)

    def tension(s):
        return sum(abs(2 * s[:i].count("A") - i) for i in range(1, len(s) + 1))

    choices = {
        "".join(s) for s in product(*(("AB", "BA") if t == "C" else (t,) for t in word))
    }
    yield "rehearsal", opt({s: tension(s) for s in choices}, min)
    starts = {}
    for i, j in combinations(range(len(word) + 1), 2):
        starts.setdefault(word[i:j], []).append(tuple(A)[i])
    repeat = {s: v for s, v in starts.items() if len(v) > 1}
    key = min(repeat, key=lambda s: (-len(s), s), default="")
    yield "repeats", (len(repeat), key, tuple(repeat.get(key, ())))

    @cache
    def reduce(s):
        choices = [
            reduce(s[:i] + s[i + 3 :])
            for i in range(len(s) - 2)
            if s[i : i + 3] == "ABC"
        ]
        if not choices:
            return int(not s), len(s), s
        return sum(t[0] for t in choices), *min(t[1:] for t in choices)

    yield "program", reduce(word)

    def ok(s):
        return len(s) % 2 == 0 and all(
            (a == b) == (i % 2 == 0) for i, (a, b) in enumerate(zip(s, s[1:]))
        )

    yield (
        "double",
        opt({s: weight(s) for s in subsets(P) if ok("".join(map(A.get, s)))}),
    )

    @cache
    def match(s):
        if not s:
            return ((),)
        out = list(match(s[1:]))
        for i in range(1, len(s)):
            if A[s[0]] != A[s[i]]:
                out.extend(
                    ((s[0], s[i]),) + x + y
                    for x in match(s[1:i])
                    for y in match(s[i + 1 :])
                )
        return tuple(out)

    yield "dance", opt({s: sum(dist(p, q) for p, q in s) for s in match(tuple(A))})

    @cache
    def edit(a, b):
        if not a or not b:
            return len(a) + len(b)
        return min(
            1 + edit(a[1:], b), 1 + edit(a, b[1:]), (a[0] != b[0]) + edit(a[1:], b[1:])
        )

    yield (
        "matinee",
        opt(
            {
                s: edit("".join(map(A.get, s)), "".join(A[p] for p in A if p not in s))
                for s in subsets(P)
            },
            min,
        ),
    )
    queues = [[p for p in A if p[0] == r] for r in R]
    order = []
    weights = []
    missed = Counter()
    upsets = 0
    while heads := {q[0] for q in queues if q}:
        p = min(heads, key=lambda q: (-wt[q] - missed[q], q))
        order.append(p)
        weights.append(wt[p] + missed[p])
        upsets += int(any(wt[q] > wt[p] for q in heads))
        missed.update(heads - {p})
        queues[p[0]].pop(0)
    yield "delays", (tuple(order), tuple(weights), upsets)
    pos = {p: p for p in A}
    log = []
    while True:
        wants = {
            p: add(p, dirs[{"A": 3, "B": 1, "C": 0}[A[q]]]) for p, q in pos.items()
        }
        requests = Counter(wants.values())
        new = {}
        moves = 0
        for p, q in pos.items():
            t = wants[p]
            if t not in allcells:
                continue
            if t in seats and t not in pos and requests[t] == 1:
                new[t] = q
                moves += 1
            else:
                new[p] = q
        if pos == new:
            break
        log.append((moves, len(pos) - len(new)))
        pos = new
    yield (
        "exits",
        (tuple(log), render({p: A[q] for p, q in pos.items()}), ordered(pos.values())),
    )
    a = A.copy()
    moves = []
    for p in sorted(P, key=lambda p: (-wt[p], p)):
        choices = {q for q in seats - a.keys() if q[0] < p[0]}
        if choices:
            q = min(choices, key=lambda q: (dist(p, q), q))
            a[q] = a.pop(p)
            moves.append((p, q))
    yield "upgrade", (tuple(moves), render(a), sum(p[0] - q[0] for p, q in moves))
    a = A.copy()
    seen = {}
    log = []
    while (key := (render(a), len(log) % 2)) not in seen:
        seen[key] = len(log)
        b = {}
        n = 0
        for (i, j), t in a.items():
            q = ((i + 1) % h, j) if len(log) % 2 else (i, (j + 1) % w)
            if q in seats - a.keys():
                n += 1
                b[q] = t
            else:
                b[i, j] = t
        a = b
        log.append(n)
    yield "shuffle", (seen[key], len(log) - seen[key], tuple(log))
    a = A.copy()
    history = []
    changed = set()
    while "".join(a.values()) not in history:
        history.append("".join(a.values()))
        new = {
            p: next(
                (
                    a[q]
                    for q in G[p]
                    if (types.index(a[p]) - types.index(a[q])) % 3 == 1
                ),
                a[p],
            )
            for p in A
        }
        changed |= {p for p in P if a[p] != new[p]}
        a = new
    yield (
        "masks",
        (
            tuple(history),
            len(history) - history.index("".join(a.values())),
            ordered(P - changed),
        ),
    )
    swaps = {}
    swaps_available = [(p, q) for p, q in combinations(A, 2) if A[p] != A[q]]
    for n in range(3):
        for s in combinations(swaps_available, n):
            if len(set(sum(s, ()))) != 2 * n:
                continue
            a = A.copy()
            for p, q in s:
                a[p], a[q] = a[q], a[p]
            swaps[s] = sum(a[p] == a[q] for p, q in edges)
    yield "wardrobe", opt(swaps, min)
    yield (
        "subscriptions",
        opt(
            {
                (rs, cs): 2 * (len(rs) + len(cs))
                + sum((i in rs) != (j in cs) for i, j in D)
                for rs, cs in product(subsets(R), subsets(C))
                if all(i in rs or j in cs for i, j in P)
            },
            min,
        ),
    )
    scores = {}
    for s in subsets(seats):
        if all(sum(i == r for i, j in s) % 2 == 0 for r in R) and all(
            sum(j == c for i, j in s) % 2 == 0 for c in C
        ):
            scores[s] = weight(P & set(s)) - len(D & set(s))
    yield "headsets", opt(scores)

    def runs_score(s):
        n = 0
        for i in R:
            a = 0
            for j in s:
                a = a + 1 if (i, j) in P else 0
                if a:
                    n += 2 * a - 1
        return n

    yield "sections", opt({s: runs_score(s) for s in permutations(C)})
    scores = {}
    for rs, cs in product(subsets(R), subsets(C)):
        a = [s[::-1] if i in rs else s for i, s in enumerate(rows)]
        scores[rs, cs] = sum(
            a[h - 1 - i if j in cs else i][j] != rows[h - 1 - i][w - 1 - j]
            for i, j in allcells
        )
    yield "mirrors", opt(scores, min)

    @cache
    def route(p, left):
        if not left:
            return 0, 1, ()
        choices = []
        for q in left:
            if p and A[p] == A[q]:
                continue
            n, c, s = route(q, left - {q})
            if c:
                choices.append((n + (dist(p, q) if p else 0), c, (q,) + s))
        if not choices:
            return 0, 0, ()
        m = min(choices)[0]
        return (
            m,
            sum(c for n, c, s in choices if n == m),
            min(s for n, c, s in choices if n == m),
        )

    yield "autographs", route((), frozenset(P))
    yield (
        "balconies",
        opt(
            {
                s: weight(s) * (s[-1][1] - s[0][1] + 2 - len(s))
                for s in subsets(P)
                if s and all(a < c and b < d for (a, b), (c, d) in zip(s, s[1:]))
            }
        ),
    )

    def choir(plan, loads):
        if len(plan) == len(P):
            yield tuple(plan.values()), max(loads) - min(loads)
            return
        p = tuple(A)[len(plan)]
        for i in set(range(3)) - {plan[q] for q in G[p] & plan.keys()}:
            yield from choir(
                plan | {p: i}, [v + wt[p] * (j == i) for j, v in enumerate(loads)]
            )

    yield "chorus", opt(dict(choir({}, [0, 0, 0])), min)

    @cache
    def group(left):
        if not left:
            return 0, 1, ()
        p = min(left)
        opts = []
        for n in range(3):
            for extra in combinations(sorted(left - {p}), n):
                s = (p,) + extra
                if len({A[q] for q in s}) != len(s):
                    continue
                v, c, path = group(left - set(s))
                opts.append(
                    (
                        v
                        + len(s) ** 2
                        - sum(dist(x, y) for x, y in combinations(s, 2)),
                        c,
                        (s,) + path,
                    )
                )
        best = max(opts)[0]
        return (
            best,
            sum(c for n, c, s in opts if n == best),
            min(s for n, c, s in opts if n == best),
        )

    yield "lounges", group(frozenset(P))


def cases():
    for rows in layouts():
        for name, result in answers(rows):
            yield "plot_" + name, rows.copy(), result

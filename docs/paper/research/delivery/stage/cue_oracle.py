"""Independent expected values for theater lighting cues."""

from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations, product
from math import gcd
from random import Random

B = range(1, 6)
T = "RGB"
V = range(1, 9)


def values(r):
    return tuple(n for b, t, n in r)


def blocks(r):
    return combinations(range(len(r) + 1), 2)


def cue_fade(r):
    h = dict.fromkeys(B, 0)
    goal = h.copy()
    sums, sync = [], []
    for i, (b, t, n) in enumerate(r):
        if t == "R":
            goal[b] = n
        elif t == "G":
            goal[b] = min(8, goal[b] + n)
        else:
            h[b] = n
        for x in B:
            h[x] += (goal[x] > h[x]) - (goal[x] < h[x])
        sums.append(sum(h.values()))
        if goal == h:
            sync.append(i)
    return tuple(sums), tuple(sync), tuple(h.values())


def cue_blackout(r):
    m = set()
    a = dict.fromkeys(B, 0)
    end = lost = 0
    out = []
    for i, (b, t, n) in enumerate(r):
        if t == "R":
            a[b] = n
        elif t == "G":
            m ^= {b}
        else:
            end = max(end, i + n)
        v = sum(a[x] for x in B if x not in m and i >= end)
        lost += sum(a.values()) - v
        out.append(v)
    return tuple(out), lost, tuple(sorted(m))


def cue_palette(r):
    p = list(T)
    a = dict.fromkeys(B, "-")
    out = []
    for b, t, n in r:
        if t == "R":
            k = n % 3
            p = p[-k:] + p[:-k]
        elif t == "G":
            k = 1 + n % 3
            p[:k] = p[:k][::-1]
        else:
            a[b] = p.pop(0)
            out.append(a[b])
            p.append(a[b])
    return tuple(out), tuple(a.values()), tuple(p)


def cue_board(r):
    q = {b: [] for b in B}
    p = 1
    served, done = [], []
    for i, (b, t, n) in enumerate(r):
        q[b].append([i, n])
        while not q[p]:
            p = p % 5 + 1
        j, k = q[p][0]
        served.append(j)
        if k == 1:
            done.append(j)
            q[p].pop(0)
        else:
            q[p][0][1] -= 1
        p = p % 5 + 1
    return tuple(served), tuple(done), tuple(sum(k for j, k in h) for h in q.values())


def cue_ribbon(r):
    a = []
    counts = dict.fromkeys(T, 0)
    lens = []
    for b, t, n in r:
        for _ in range(n):
            a.append(t)
            if a[-3:] == [t] * 3:
                del a[-3:]
                counts[t] += 1
        if b >= 4:
            a.reverse()
        lens.append(len(a))
    return tuple(counts.values()), tuple(lens), tuple(a)


def cue_tree(r):
    d = {"": 32}
    bad = []
    for i, (b, t, n) in enumerate(r):
        k = sorted(d)[(b - 1) % len(d)]
        if t == "R":
            v = d.pop(k)
            d[k + "0"] = v // 2
            d[k + "1"] = v - v // 2
        elif t == "G":
            d[k] += n
        else:
            other = k[:-1] + ("0" if k.endswith("1") else "1")
            if k and other in d:
                d[k[:-1]] = d.pop(k) + d.pop(other)
            else:
                bad.append(i)
    return tuple(sorted(d.items())), tuple(bad)


def cue_trip(r):
    a = dict.fromkeys(B, 0)
    end = a.copy()
    trips, ignored = [], []
    for i, (b, t, n) in enumerate(r):
        if end[b] > i:
            ignored.append(i)
        else:
            a[b] += n
            if a[b] > 9:
                trips.append(i)
                a[b] = 0
                end[b] = i + 3
        for x in B:
            if x != b:
                a[x] = max(0, a[x] - 1)
    return tuple(trips), tuple(ignored), tuple(a.values())


def cue_deadline(r):
    q = {}
    run, done, lost = [], [], []
    for i in range(len(r) + 8):
        if i < len(r):
            b, t, n = r[i]
            q[i] = (i + n, b)
        for j, (end, h) in list(q.items()):
            if i == end:
                lost.append((j, h))
                del q[j]
        if q:
            j = min(q, key=lambda x: (q[x], x))
            run.append(j)
            end, h = q.pop(j)
            if h == 1:
                done.append(j)
            else:
                q[j] = end, h - 1
    return (
        tuple(run),
        tuple(done),
        tuple(sorted(lost, key=lambda x: (x[0] + r[x[0]][2], x[0]))),
    )


def cue_patch(r):
    p = list(B)
    travel = dict.fromkeys(B, 0)
    idle = []
    for i, (b, t, n) in enumerate(r):
        old = p[:]
        x, y = p.index(b), (n - 1) % 5
        if t == "R":
            p[x], p[y] = p[y], p[x]
        elif t == "G":
            p.insert(y, p.pop(x))
        else:
            lo, hi = sorted((x, y))
            p[lo : hi + 1] = p[lo : hi + 1][::-1]
        for k in B:
            travel[k] += abs(p.index(k) - old.index(k))
        if old == p:
            idle.append(i)
    return tuple(p), tuple(travel.values()), tuple(idle)


def cue_pan(r):
    x = y = dy = 0
    dx = 1
    seen = {(0, 0)}
    first = ()
    for i, (b, t, n) in enumerate(r):
        if t == "R":
            dx, dy = dy, -dx
        if t == "G":
            dx, dy = -dy, dx
        for s in range(1, n + 1):
            x += dx
            y += dy
            if not first and (x, y) in seen:
                first = i, s, (x, y)
            seen.add((x, y))
    return (x, y), len(seen), first


def cue_gel(r):
    d = {}
    changes = []
    for i, (b, t, n) in enumerate(r):
        seats = range(b, b + n)
        changes.append(sum(x in d and r[d[x]][1] != t for x in seats))
        for x in seats:
            d[x] = i
    out = []
    for x in sorted(d):
        t = r[d[x]][1]
        if out and out[-1][1] == x - 1 and out[-1][2] == t:
            out[-1] = out[-1][0], x, t
        else:
            out.append((x, x, t))
    return tuple(changes), tuple(out), tuple(sorted(set(d.values())))


def cue_strobe(r):
    d = {}
    for i, (b, t, n) in enumerate(r):
        for k in range(b):
            d.setdefault(i + k * n, []).append(t)
    peak = max(map(len, d.values()), default=0)
    return (
        tuple(sorted(x for x in d if len(set(d[x])) == 3)),
        peak,
        tuple(sorted((x, peak) for x in d if len(d[x]) == peak)),
        len(d),
    )


def cue_crate(r):
    left = []
    colors = []
    boxes = []
    blocked = []
    for i, (b, t, n) in enumerate(r):
        opts = [(v, j) for j, v in enumerate(left) if n <= v and t not in colors[j]]
        if not opts:
            if any(v >= n for v in left):
                blocked.append(i)
            j = len(left)
            left.append(10)
            colors.append(set())
            boxes.append([])
        else:
            j = min(opts)[1]
        left[j] -= n
        colors[j].add(t)
        boxes[j].append(i)
    return tuple(map(tuple, boxes)), tuple(left), tuple(blocked)


def cue_dim(r):
    a = {b: dict.fromkeys(T, 0) for b in B}
    q = dict.fromkeys(T, 0)
    out = []
    for i, (b, t, n) in enumerate(r):
        h = a[b]
        h[t] = n
        if sum(h.values()) > 10:
            out.append(i)
        while sum(h.values()) > 10:
            x = max((x for x in T if x != t), key=h.get)
            q[x] += 1
            h[x] -= 1
    return tuple(tuple(h.values()) for h in a.values()), tuple(q.values()), tuple(out)


def cue_hook(r):
    a = {b: [] for b in B}
    out = []
    lost = 0
    for b, t, n in r:
        if t == "G":
            out.append(n * sum(a[b]))
        else:
            x = b if t == "R" else b % 5 + 1
            a[x].extend([n] if t == "R" else a[b])
            lost += max(0, len(a[x]) - 5)
            a[x] = a[x][-5:]
    return tuple(out), lost, tuple(map(tuple, a.values()))


def cue_prism(r):
    opts = []
    for i, j in blocks(r):
        h = [sum(n for b, t, n in r[i:j] if t == c) for c in T]
        if 2 * max(h) < sum(h):
            opts.append((sum(h), i, j))
    m = max((s for s, i, j in opts), default=0)
    return len(opts), m, tuple((i, j) for s, i, j in opts if s == m)


def cue_cycle(r):
    lengths = []
    q = r + r
    for i in range(len(r)):
        d = Counter()
        for b, t, n in r:
            d[b] += n
        for j in range(i, i + len(r)):
            b, t, n = q[j]
            d[b] -= 2 * n
            if max(d.values()) <= 0:
                lengths.append(j - i + 1)
                break
    p = tuple(i for i, h in enumerate(lengths) if h == min(lengths))
    return tuple(lengths), p, sum(values(q[p[0] : p[0] + min(lengths)])) if p else 0


def cue_swap(r):
    a = values(r)

    def cost(h):
        return sum(abs(x - y) for x, y in zip(h, h[1:]))

    opts = []
    for i, j in combinations(range(len(a)), 2):
        h = list(a)
        h[i], h[j] = h[j], h[i]
        opts.append((cost(a) - cost(h), i, j, tuple(h)))
    m = max((x[0] for x in opts), default=0)
    return (
        m,
        tuple((i, j) for x, i, j, h in opts if x == m),
        min((h for x, i, j, h in opts if x == m), default=a),
    )


def cue_even(r):
    def missing(h):
        return next(x for x in range(1, 10) if x not in h)

    a = values(r)
    p = tuple(missing(a[:i]) for i in range(len(a) + 1))
    opts = [(j - i, i, j) for i, j in blocks(a) if missing(a[i:j]) == p[-1]]
    return (
        p,
        tuple(i for i in range(len(a)) if p[i + 1] > p[i]),
        tuple((i, j) for z, i, j in opts if z == min(opts)[0]),
    )


def cue_shift(r):
    scores, counts = [], []
    for d in range(1, len(r)):
        pairs = list(zip(r, r[d:]))
        scores.append(sum(x[2] * y[2] * (1 if x[1] == y[1] else -1) for x, y in pairs))
        counts.append(sum(x[1] == y[1] for x, y in pairs))
    p = tuple(i + 1 for i, s in enumerate(scores) if s == max(scores))
    return tuple(scores), p, counts[p[0] - 1] if p else 0


def cue_game(r):
    @lru_cache(None)
    def play(i, j):
        if i == j:
            return 0, 0, ()
        opts = []
        for k, x, y in [(i, i + 1, j), (j - 1, i, j - 1)]:
            a, b, p = play(x, y)
            opts.append((r[k][2] + b, a, (k,) + p))
        return max(opts, key=lambda x: x[0])

    return play(0, len(r))


def cue_burst(r):
    @lru_cache(None)
    def best(p):
        if not p:
            return 0, (), 1
        a = (1,) + tuple(r[i][2] for i in p) + (1,)
        opts = []
        for j, i in enumerate(p):
            s, q, k = best(p[:j] + p[j + 1 :])
            opts.append((s + a[j] * a[j + 1] * a[j + 2], (i,) + q, k))
        m = max(s for s, q, k in opts)
        return (
            m,
            min(q for s, q, k in opts if s == m),
            sum(k for s, q, k in opts if s == m),
        )

    return best(tuple(range(len(r))))


def cue_cables(r):
    @lru_cache(None)
    def choose(i, j):
        if i >= j:
            return 0, 0, ()
        opts = [choose(i + 1, j)]
        for k in range(i + 1, j):
            if r[i][1] != r[k][1]:
                x, c, p = choose(i + 1, k)
                y, d, q = choose(k + 1, j)
                opts.append(
                    (x + y - min(r[i][2], r[k][2]), c + d - 1, ((i, k),) + p + q)
                )
        return min(opts)

    s, k, p = choose(0, len(r))
    used = {i for pair in p for i in pair}
    return -s, p, tuple(i for i in range(len(r)) if i not in used)


def cue_contrast(r):
    opts = [(0, ())]
    for b, t, n in r:
        opts = [
            (c + n * (x != t), p + (x,))
            for c, p in opts
            for x in T
            if not p or p[-1] != x
        ]
    opts = [(c, p) for c, p in opts if len(p) < 2 or p[0] != p[-1]]
    c, p = min(opts)
    return c, p, sum(s == c for s, q in opts)


def cue_sync(r):
    @lru_cache(None)
    def solve(state):
        heads = {p[0] for p in state if p}
        if not heads:
            return 0, (), 1
        opts = []
        for x in heads:
            j, p, k = solve(tuple(h[1:] if h and h[0] == x else h for h in state))
            opts.append((j + 1, (x,) + p, k))
        j, p, _ = min(opts)
        return j, p, sum(k for y, q, k in opts if y == j)

    return solve(tuple(tuple(n for b, t, n in r if t == x) for x in T))


def cue_stream(r):
    opts = []
    for p in product((1, 2), repeat=len(r)):
        c = prev = 0
        a = [1, 1]
        for x, (b, t, n) in zip(p, r):
            c += abs(n - a[x - 1]) + 2 * (prev == x)
            prev = x
            a[x - 1] = n
        opts.append((c, p, tuple(a)))
    return min(opts)


def cue_shows(r):
    opts = []

    def visit(i, ends, p, s, h):
        if i == len(r):
            opts.append((-s, h, p))
            return
        visit(i + 1, ends, p, s, h)
        live = tuple(x for x in ends if x > i)
        if len(live) < 2:
            b, t, n = r[i]
            visit(i + 1, live + (i + b,), p + (i,), s + n, h + b)

    visit(0, (), (), 0, 0)
    c, h, p = min(opts)
    return -c, h, p


def cue_chord(r):
    opts = []
    for p in product(*([i for i, x in enumerate(r) if x[1] == t] for t in T)):
        if len({r[i][0] for i in p}) == 3:
            opts.append((abs(sum(r[i][2] for i in p) - 13), max(p) - min(p), p))
    d, h, _ = min(opts, default=(-1, -1, ()))
    return d, h, tuple(p for c, k, p in opts if (d, h) == (c, k))


def cue_total(r):
    d = {0: (1, "")}
    for x in values(r):
        e = {}
        for v, (count, p) in d.items():
            for w, c in ((v + x, "+"), (v - x, "-")):
                if 0 <= w <= 10:
                    k, q = e.get(w, (0, p + c))
                    e[w] = k + count, min(q, p + c)
        d = e
    return (min(d), *d[min(d)]) if d else (-1, 0, "")


def cue_shutter(r):
    k = len({b for b, t, n in r})
    opts = []
    for p in combinations(range(len(r)), k):
        lamps = tuple(r[i][0] for i in p)
        if len(set(lamps)) == k:
            opts.append((tuple(r[i][2] for i in p), lamps, p))
    return min(opts)


def cue_bracket(r):
    a = values(r)

    @lru_cache(None)
    def solve(i, j):
        if j - i <= 1:
            return 0, 1, ()
        opts = []
        for k in range(i + 1, j):
            x, c, p = solve(i, k)
            y, d, q = solve(k, j)
            opts.append((x + y + abs(sum(a[i:k]) - sum(a[k:j])), c * d, (k,) + p + q))
        m = min(s for s, k, p in opts)
        return (
            m,
            sum(k for s, k, p in opts if s == m),
            min(p for s, k, p in opts if s == m),
        )

    return solve(0, len(a))


def cue_network(r):
    def forest(p):
        g = list(range(6))
        for i in p:
            b, t, n = r[i]
            u, v = g[b], g[(n - 1) % 5 + 1]
            if u == v:
                return False
            g = [u if x == v else x for x in g]
        return True

    for k in range(min(len(r), 4), -1, -1):
        opts = [
            (sum(r[i][2] for i in p), p)
            for p in combinations(range(len(r)), k)
            if forest(p)
        ]
        if opts:
            c, p = min(opts)
            return (
                c,
                p,
                tuple(sorted(set.intersection(*(set(q) for s, q in opts if s == c)))),
            )


def cue_tour(r):
    d = Counter()
    for x, y in zip(r, r[1:]):
        d[x[0], y[0]] += y[2]
    opts = []
    for q in permutations(range(2, 6)):
        p = (1,) + q + (1,)
        opts.append((5 + sum(d[x, y] for x, y in zip(p, p[1:])), p))
    s, p = min(opts)
    return s, p, sum(c == s for c, q in opts)


def cue_elect(r):
    for k in range(min(5, len(r)), -1, -1):
        opts = []
        for p in combinations(range(len(r)), k):
            if len({r[i][0] for i in p}) == len({r[i][2] for i in p}) == k:
                opts.append((-sum(r[i][1] == "R" for i in p), p))
        if opts:
            c, p = min(opts)
            return k, -c, p, sum(x == c for x, q in opts)


def cue_aisle(r):
    free = set(product(B, V)) - {(b, n) for b, t, n in r}
    layer = {(1, 1): (1, ((1, 1),))} if (1, 1) in free else {}
    d = 0
    while layer:
        if (5, 8) in layer:
            return d, *layer[5, 8]
        free -= layer.keys()
        nxt = {}
        for (x, y), (k, p) in layer.items():
            for a, b in free:
                if max(abs(a - x), abs(b - y)) == 1:
                    m, q = nxt.get((a, b), (0, p + ((a, b),)))
                    nxt[a, b] = m + k, min(q, p + ((a, b),))
        layer = nxt
        d += 1
    return -1, 0, ()


def cue_triangles(r):
    opts = []
    right = 0
    for p in combinations(range(len(r)), 3):
        q = [(r[i][0], r[i][2]) for i in p]
        (x, y), (a, b), (u, v) = q
        s = abs((a - x) * (v - y) - (b - y) * (u - x))
        if s:
            opts.append((-s, p))
            h, j, k = sorted(
                (a - x) ** 2 + (b - y) ** 2 for (x, y), (a, b) in combinations(q, 2)
            )
            right += h + j == k
    s, p = min(opts, default=(0, ()))
    return len(opts), -s, p, right


def cue_ray(r):
    cells = sorted({(b, n) for b, t, n in r})
    opts = []
    for x, y in cells:
        slopes = set()
        for a, b in cells:
            g = gcd(x - a, y - b)
            if g:
                slopes.add(((x - a) // g, (y - b) // g))
        opts.append(((x, y), len(slopes)))
    return (
        tuple(opts),
        tuple(p for p, c in opts if c == max(h for q, h in opts)),
        sum(c for p, c in opts) // 2,
    )


def cue_frame(r):
    q = {(b, n) for b, t, n in r}
    opts = []
    for x, y in q:
        for a, b in q:
            if (
                a > x
                and b > y
                and (x, b) in q
                and (a, y) in q
                and not any(x < i < a and y < j < b for i, j in q)
            ):
                opts.append(((a - x) * (b - y), (x, y, a, b)))
    m = max((s for s, p in opts), default=0)
    return len(opts), m, tuple(sorted(p for s, p in opts if s == m))


def cue_shadow(r):
    p = []
    for s in range(-3, 4):
        a = [n - s * i for i, n in enumerate(values(r))]
        p.append({i for i, x in enumerate(a) if not i or x > max(a[:i])})
    c = tuple(map(len, p))
    return (
        c,
        tuple(i - 3 for i, v in enumerate(c) if v == max(c)),
        tuple(sorted(set.intersection(*p))),
    )


def cue_braid(r):
    c = [0] * len(r)
    points = set()
    for i, j in combinations(range(len(r)), 2):
        x = r[i][0] - r[j][0]
        y = r[j][2] - r[i][2]
        if x * y > 0:
            c[i] += 1
            c[j] += 1
            g = gcd(x, y)
            points.add((abs(x) // g, abs(x + y) // g))
    return sum(c) // 2, tuple(c), tuple(sorted(points, key=lambda p: p[0] / p[1]))


def cue_eliminate(r):
    q = list(range(len(r)))
    d = 1
    j = flips = 0
    out = []
    while len(q) > 1:
        j = (j + d * (r[q[j]][2] - 1)) % len(q)
        out.append(q.pop(j))
        if r[out[-1]][1] == "B":
            flips += 1
            d = -d
        j = (j - (d < 0)) % len(q)
    return tuple(out), q[0] if q else -1, flips


def cue_shuffle(r):
    p = list(range(len(r)))
    for b, t, n in r:
        p[:n] = p[:n][::-1]
        k = b % len(p)
        p = p[k:] + p[:k]
    used = set()
    cycles = []
    order = 1
    for i in range(len(p)):
        if i in used:
            continue
        c = []
        while i not in used:
            c.append(i)
            used.add(i)
            i = p[i]
        cycles.append(tuple(c))
        order = order * len(c) // gcd(order, len(c))
    return tuple(p), tuple(cycles), order


def cue_codec(r):
    d = {x: i + 1 for i, x in enumerate(T)}
    a = "".join(t for b, t, n in r)
    codes, starts = [], []
    i = 0
    while i < len(a):
        p = max((x for x in d if a.startswith(x, i)), key=len)
        starts.append(i)
        codes.append(d[p])
        i += len(p)
        if i < len(a):
            d[p + a[i]] = len(d) + 1
    return tuple(codes), tuple(d)[3:], tuple(starts)


def cue_trie(r):
    s = "".join(t for b, t, n in r)
    c = Counter(s[i:j] for i, j in blocks(r))
    lengths = tuple(
        next((j - i for j in range(i + 1, len(s) + 1) if c[s[i:j]] == 1), 0)
        for i in range(len(r))
    )
    return lengths, len(c), sum(v > 1 for v in c.values())


def cue_gradual(r):
    a = values(r)
    c = []
    best = ()
    for k in range(1, len(a) + 1):
        p = [
            p
            for p in combinations(range(len(a)), k)
            if len({a[j] - a[i] for i, j in zip(p, p[1:])}) <= 1
        ]
        c.append(len(p))
        if p:
            best = p[0]
    return tuple(c), best, a[best[1]] - a[best[0]] if len(best) >= 2 else 0


def cue_merge(r):
    a = tuple(b for b, t, n in r)

    @lru_cache(None)
    def count(p):
        if not p:
            return 1
        return sum(count(p[: p.index(x)] + p[p.index(x) + 1 :]) for x in set(p))

    p = tuple(sorted(a))
    size = count(p)
    rank = 0
    for x in a:
        for y in set(p):
            if y < x:
                j = p.index(y)
                rank += count(p[:j] + p[j + 1 :])
        j = p.index(x)
        p = p[:j] + p[j + 1 :]
    for i in range(len(a) - 2, -1, -1):
        if a[i] < a[i + 1]:
            h = sorted(a[i:])
            x = next(x for x in h if x > a[i])
            h.remove(x)
            return size, rank, a[:i] + (x,) + tuple(h)
    return size, rank, ()


def cue_harmony(r):
    c = Counter()
    opts = []
    a = values(r)
    for i, j in blocks(r):
        g = gcd(*a[i:j])
        c[g] += 1
        if g > 1:
            opts.append((j - i, i, j))
    m = max((k for k, i, j in opts), default=0)
    return tuple(sorted(c.items())), m, tuple((i, j) for k, i, j in opts if k == m)


def cue_dark(r):
    a = values(r)
    p = list(range(len(a)))
    out = []
    while True:
        gone = tuple(j for i, j, k in zip(p, p[1:], p[2:]) if a[j] < min(a[i], a[k]))
        if not gone:
            break
        out.append(gone)
        p = [x for x in p if x not in gone]
    return tuple(out), tuple(p), max((j - i for i, j in zip(p, p[1:])), default=0)


def cue_steps(r):
    a = values(r)
    p, q = [], []
    first = -1
    while a:
        if first < 0 and len(set(a)) == 1:
            first = len(p)
        p.append(a[0])
        q.append(sum(a))
        a = tuple(abs(x - y) for x, y in zip(a, a[1:]))
    return tuple(p), tuple(q), first


def cue_flicker(r):
    opts = []
    for p in product(*(t if t != "G" else "RB" for b, t, n in r)):
        h = peak = 0
        for x in p:
            h += 1 if x == "R" else -1
            if h < 0:
                break
            peak = max(peak, h)
        if h == 0:
            opts.append((peak, "".join(p)))
    return len(opts), *min(opts, default=(-1, ""))


REPORTS = tuple(v for k, v in globals().items() if k.startswith("cue_"))


def samples():
    for spec in (
        "",
        "1R1",
        "5G8",
        "2B2",
        "3G5 3G5 3G5 3G5 3G5 3G5",
        "1R2 2G3 3B4 4R5 5G6 1B7 2R8",
        "3R4 3R4 3B1 1G1 3G8 3R8 3B7 3R6",
        "4R2 5R1 4G1 4B2 5G1 4R1 5B8",
        "1R4 4G4 1B7 4B7 3R6 1G4 5R3 2B1",
        "1R8 2R7 3R6 4R5 5R4 4R3 3R2 2R1",
        "3R8 2G7 5B6 2B4 2G5 2R6 2R5 2B8",
        "1B2 1B2 1B2 1B2 2B2 3B2 5G2",
        "3R2 3G2 3B2 3R2 3G2 3B2",
    ):
        yield [(int(x[0]), x[1], int(x[2])) for x in spec.split()]
    rng = Random(477013)
    for i in range(19):
        yield [(rng.choice(B), rng.choice(T), rng.choice(V)) for _ in range(3 + i % 10)]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

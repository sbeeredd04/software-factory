"""Independent expected values for greenhouse sensor events."""

from collections import Counter
from itertools import combinations, permutations, product
from random import Random

B = range(4)
V = range(1, 8)
T = "DHL"


def values(r):
    return tuple(n for b, t, n in r)


def blocks(r):
    return combinations(range(len(r) + 1), 2)


def subsets(r):
    for k in range(len(r) + 1):
        yield from combinations(range(len(r)), k)


def cue_condense(r):
    a = [0] * 4
    lost = sent = 0
    for b, t, n in r:
        if t == "D":
            a[b] += n
        elif t == "H":
            z = min(a[b], n)
            a[b] -= z
            lost += z
        else:
            q, a[b] = divmod(a[b], 3)
            sent += 3 * q
            for x in B:
                if x != b:
                    a[x] += q
    return lost, sent, tuple(a)


def cue_warning(r):
    hot = set()
    prev = [0] * 4
    ticks = [0] * 4
    up, down = [], []
    for i, (b, t, n) in enumerate(r):
        if b not in hot and min(n, prev[b]) >= 5:
            hot.add(b)
            up.append(i)
        if b in hot and n <= 2:
            hot.remove(b)
            down.append(i)
        prev[b] = n
        for x in hot:
            ticks[x] += 1
    return tuple(up), tuple(down), tuple(ticks)


def cue_filter(r):
    a = [[] for _ in B]
    out = []
    for i, (b, t, n) in enumerate(r):
        h = sorted(a[b][-3:])
        if len(h) > 1 and abs(n - h[(len(h) - 1) // 2]) > 2:
            out.append(i)
        else:
            a[b].append(n)
    return tuple(out), tuple(map(sum, a)), tuple(x[-1] if x else 0 for x in a)


def cue_drift(r):
    a = [0] * 4
    peak = 0
    m = []
    for b, t, n in r:
        a = [v + (v < 0) - (v > 0) for v in a]
        if t == "L":
            m.append(n + a[b])
            a[b] = 0
        else:
            a[b] += n if t == "H" else -n
        peak = max(peak, abs(a[b]))
    return tuple(m), tuple(a), peak


def cue_pair(r):
    held = []
    pairs = []
    lost = 0
    for i, (b, t, n) in enumerate(r):
        if t == "L":
            gone = [j for j in held if r[j][0] == b]
            lost += len(gone)
            for j in gone:
                held.remove(j)
        else:
            options = [
                (abs(n - r[j][2]), j)
                for j in held
                if r[j][0] != b and r[j][1] != t and abs(n - r[j][2]) <= 1
            ]
            if options:
                j = min(options)[1]
                held.remove(j)
                pairs.append((j, i))
            else:
                held.append(i)
    return tuple(pairs), lost, tuple(held)


def cue_lease(r):
    pending = {}
    out = []
    cancel = []
    for i, (b, t, n) in enumerate(r):
        z = sum(r[j][2] for j in pending if pending[j] == i)
        if z:
            out.append((i, z))
        pending = {j: end for j, end in pending.items() if end > i}
        local = [j for j in pending if r[j][0] == b]
        if t == "D":
            pending[i] = i + b + 1
        elif t == "H":
            for j in local:
                pending[j] += n
        elif local:
            j = max(local, key=lambda j: r[j][2])
            del pending[j]
            cancel.append(j)
    for end in sorted(set(pending.values())):
        out.append((end, sum(r[j][2] for j in pending if pending[j] == end)))
    return tuple(out), tuple(cancel)


def cue_pressure(r):
    p = [3] * 4
    seq, c = [], []
    for b, t, n in r:
        p[b] += n
        k = len(seq)
        while max(p) >= 8:
            x = next(x for x in B if p[x] >= 8)
            seq.append(x)
            p[x] -= 5
            p[x - 1] += 2
            p[(x + 1) % 4] += 2
        c.append(len(seq) - k)
    return tuple(seq), tuple(c), tuple(p)


def cue_fuse(r):
    g = [{b} for b in B]
    c = [0] * 4
    sizes = []
    for b, t, n in r:
        if t == "D":
            x = g[b] | g[n % 4]
            for j in x:
                g[j] = x
        elif t == "H":
            g[b].remove(b)
            g[b] = {b}
        else:
            for j in g[b]:
                c[j] += n
        sizes.append(len(set(map(min, g))))
    return tuple(c), tuple(sizes), tuple(map(min, g))


def cue_cache(r):
    c = {}
    hits, ev = [], []
    for i, (b, t, n) in enumerate(r):
        k = b, t
        if k in c:
            hits.append(i)
            n += c.pop(k)
        elif len(c) == 3:
            ev.append(min(c, key=c.get))
            del c[ev[-1]]
        c[k] = n
        if t == "L":
            c = {x: v // 2 for x, v in c.items()}
    return tuple(hits), tuple(ev), tuple((*k, c[k]) for k in reversed(c))


def cue_replay(r):
    h = [[0] for _ in B]
    pos = [0] * 4
    missed = 0
    out = []
    for b, t, n in r:
        j = pos[b]
        if t == "D":
            h[b][j + 1 :] = [n]
            pos[b] += 1
        else:
            pos[b] = max(0, j - n) if t == "H" else min(len(h[b]) - 1, j + n)
            missed += n - abs(j - pos[b])
        out.append(h[b][pos[b]])
    return tuple(out), missed, tuple(map(tuple, h))


def cue_overlap(r):
    a = [
        sum(
            max(
                (
                    n - s + i
                    for i, (x, t, n) in enumerate(r)
                    if b == x and i <= s < s + n
                ),
                default=0,
            )
            for b in B
        )
        for s in range(len(r) + 7)
    ]
    return max(a), tuple(i for i, x in enumerate(a) if x and x == max(a)), sum(a)


def cue_vote(r):
    live = {}
    runs = []
    sizes = []
    for i, (b, t, n) in enumerate(r):
        live[b] = (t, i + n)
        votes = [v for v, end in live.values() if end > i]
        w = next((x for x in T if 2 * votes.count(x) > len(votes)), "-")
        sizes.append(len(votes))
        if runs and runs[-1][0] == w:
            runs[-1] = w, runs[-1][1] + 1
        else:
            runs.append((w, 1))
    return tuple(runs), tuple(sizes)


def cue_pulse(r):
    a = [0] * 4
    totals = [0] * 4
    peaks = []
    for b, t, n in r:
        a[b] += n
        q = [x // 2 for x in a]
        peaks.append(max(q))
        for j in B:
            totals[j] += q[j]
            a[j] += q[j - 1] - q[j]
    return tuple(peaks), tuple(totals), tuple(a)


def cue_stack(r):
    stack = []
    done, abort = [], []
    for i, (b, t, n) in enumerate(r):
        if t == "D":
            stack.append([i, 0])
        elif t == "H" and stack:
            stack[-1][1] += n
        elif t == "L" and any(r[j][0] == b for j, _ in stack):
            while r[stack[-1][0]][0] != b:
                abort.append(stack.pop()[0])
            done.append(tuple(stack.pop()))
    return tuple(done), tuple(abort), tuple(j for j, _ in stack)


def cue_mixer(r):
    q = []
    sums, bad = [], []
    for i, (b, t, n) in enumerate(r):
        if t == "D":
            q.extend([i] * n)
        else:
            ids = (q if t == "H" else sorted(q, key=lambda x: (-r[x][0], -x)))[:n]
            sums.append(sum(r[j][0] for j in ids))
            if len(ids) < n:
                bad.append(i)
            for j in ids:
                q.remove(j)
    return tuple(sums), tuple(bad), tuple(Counter(q).items())


def cue_shelter(r):
    need = {t for b, t, n in r}
    good = [
        (j - i, i)
        for i, j in blocks(r)
        if {t for b, t, n in r[i:j]} == need and len({b for b, t, n in r[i:j]}) == j - i
    ]
    k = min((d for d, i in good), default=0)
    p = tuple(i for d, i in good if d == k)
    return k, p, len({i + x for i in p for x in range(k)})


def cue_residual(r):
    a = values(r)

    def key(p):
        h, s = p
        e = [abs(v - h - i * s) for i, v in enumerate(a)]
        return max(e, default=0), sum(e), abs(s), s, h

    h, s = min(product(V, range(-3, 4)), key=key)
    return h, s, tuple(v - h - i * s for i, v in enumerate(a))


def cue_echo(r):
    good = []
    for i, j in combinations(range(len(r)), 2):
        d = r[j][2] - r[i][2]
        for k in range(min(j - i, len(r) - j)):
            if r[j + k][1] != r[i + k][1] or r[j + k][2] - r[i + k][2] != d:
                break
            good.append((-k - 1, abs(d), i, j, d))
    k, _, i, j, d = min(good, default=(0, 0, -1, -1, 0))
    return -k, i, j, d


def cue_mirror(r):
    a = values(r)
    good = [
        (j - i, i)
        for i, j in blocks(r)
        if all(
            r[i + k][0] == r[j - 1 - k][0] and a[i + k] + a[j - 1 - k] == 8
            for k in range((j - i) // 2)
        )
    ]
    d = max((k for k, i in good), default=0)
    p = tuple(i for k, i in good if k == d)
    return d, p, sum(sum(a[i : i + d]) for i in p)


def cue_spread(r):
    a = values(r)
    ok = [(i - j, i, j) for i, j in blocks(a) if max(a[i:j]) - min(a[i:j]) <= 2]
    p = tuple(min(z for z in ok if z[1] <= k < z[2])[1:] for k in range(len(a)))
    return p, len(set(p))


def cue_crest(r):
    a = values(r)
    good = []
    for p in subsets(r):
        h = tuple(a[i] for i in p)
        if len(h) < 3:
            continue
        j = h.index(max(h))
        if 0 < j < len(h) - 1 and all(
            (h[i] < h[i + 1] if i < j else h[i] > h[i + 1]) for i in range(len(h) - 1)
        ):
            good.append((-sum(h), -len(h), p, p[j]))
    s, _, p, j = min(good, default=(0, 0, (), -1))
    return -s, p, j


def cue_cover(r):
    opts = []
    for p in subsets(r):
        if all(any(abs(i - j) <= r[i][0] for i in p) for j in range(len(r))):
            opts.append((sum(r[i][2] for i in p), len(p), p))
    cost, _, p = min(opts)
    return cost, p, sum(c == cost for c, k, q in opts)


def cue_split(r):
    opts = []
    for p in subsets(r):
        if abs(2 * len(p) - len(r)) > 1 or (r and 0 not in p):
            continue
        q = set(range(len(r))) - set(p)
        opts.append(
            (
                abs(2 * sum(r[i][2] for i in p) - sum(values(r))),
                len({r[i][0] for i in p} & {r[i][0] for i in q}),
                p,
            )
        )
    return min(opts)


def cue_grade(r):
    d = {1: (0, (), 1)}
    for b, t, n in r:
        e = {}
        for x in V:
            opts = [v for y, v in d.items() if y <= x]
            c, p, _ = min(opts)
            e[x] = (
                c + (b + 1) * abs(n - x),
                p + (x,),
                sum(k for s, _, k in opts if s == c),
            )
        d = e
    c, p, _ = min(d.values())
    return c, p, sum(k for s, _, k in d.values() if s == c)


def cue_slice(r):
    d = [(0, 0, (), ())]
    for j in range(1, len(r) + 1):
        opts = []
        for i, (c, k, p, m) in enumerate(d):
            a = sorted(values(r[i:j]))
            h = a[(len(a) - 1) // 2]
            opts.append((c + 4 + sum(abs(x - h) for x in a), k + 1, p + (j,), m + (h,)))
        d.append(min(opts))
    c, _, p, m = d[-1]
    return c, p, m


def cue_cross(r):
    a, b = ([i for i, x in enumerate(r) if x[1] == t] for t in "DH")
    options = []
    for k in range(min(len(a), len(b)) + 1):
        for p, q in product(combinations(a, k), combinations(b, k)):
            z = tuple(zip(p, q))
            if all(r[i][0] != r[j][0] for i, j in z):
                options.append((-sum(7 - abs(r[i][2] - r[j][2]) for i, j in z), -k, z))
    c, k, p = min(options)
    return -c, -k, p


def cue_bundle(r):
    opts = []
    for p in subsets(r):
        s = sum(r[i][2] for i in p)
        if s <= 13 and max(Counter(r[i][0] for i in p).values(), default=0) <= 2:
            opts.append((-len({r[i][1] for i in p}), -s, len(p), p))
    k, s, _, p = min(opts)
    return -k, -s, p


def cue_activate(r):
    d = {0: (0, 0, ())}
    for b, t, n in r:
        d = {
            x: min(
                (c - (n if x == b else 0), k + (y != x), p + (x,))
                for y, (c, k, p) in d.items()
                if abs(x - y) != 2
            )
            for x in B
            if any(abs(x - y) != 2 for y in d)
        }
    c, k, p = min(d.values())
    return -c, k, p


def cue_trim(r):
    a = values(r)
    c, _, i, j = min(
        (
            (sum(x[0] + 1 for x in r[:i]) + sum(a[j:]), i - j, i, j)
            for i, j in blocks(a)
            if max(a[i:j]) - min(a[i:j]) <= 2
        ),
        default=(0, 0, 0, 0),
    )
    return c, i, j


def cue_pump(r):
    opts = []
    for p in subsets(r):
        h = c = 0
        for i, (b, t, n) in enumerate(r):
            if i in p:
                h -= b + 1
                if h < 0:
                    break
                c += n
            else:
                h = min(h + n, 7)
        else:
            opts.append((-c, -h, p))
    c, h, p = min(opts)
    return -c, -h, p


def arcs(r):
    return [(b, n % 4, n) for b, t, n in r if b != n % 4]


def cue_passage(r):
    d = {0: (0, 0, (0,))}
    for _ in range(3):
        for x, y, w in arcs(r):
            if x in d:
                c, k, p = d[x]
                d[y] = min(d.get(y, (999,)), (c + w, k + 1, p + (y,)))
    return tuple(d.get(x, (-1,))[0] for x in B), tuple(d.get(x, ((),))[-1] for x in B)


def cue_island(r):
    def count(rows, skip=None):
        g = {x: x for x in B if x != skip}
        for a, b, n in arcs(rows):
            if skip not in (a, b):
                g = {k: g[a] if v == g[b] else v for k, v in g.items()}
        return len(set(g.values()))

    c = count(r)
    return (
        c,
        tuple(i for i in range(len(r)) if count(r[:i] + r[i + 1 :]) > c),
        tuple(count(r, b) for b in B),
    )


def cue_order(r):
    opts = [
        (sum(n for x, y, n in arcs(r) if p.index(x) > p.index(y)), p)
        for p in permutations(B)
    ]
    c, p = min(opts)
    return c, p, sum(s == c for s, q in opts)


def cue_surge(r):
    def spread(skip):
        d = {0: -1}
        for i, (b, t, n) in enumerate(r):
            if i != skip and b in d:
                d.setdefault(n % 4, i)
        return d

    d = spread(None)
    return tuple(d.get(x, -2) for x in B), tuple(
        i for i in range(len(r)) if len(spread(i)) < len(d)
    )


def cue_cut(r):
    opts = []
    for p in ((0,), (0, 1), (0, 2), (0, 1, 2)):
        ids = {i for i, (b, t, n) in enumerate(r) if b in p and n % 4 not in p}
        opts.append((sum(r[i][2] for i in ids), p, ids))
    c, p, _ = min(opts)
    return c, p, tuple(sorted(set.intersection(*(ids for s, q, ids in opts if s == c))))


def cue_plot(r):
    left = {(b, n) for b, t, n in r}
    out = []
    while left:
        start = min(left)
        seen = {start}
        todo = [start]
        edge = 0
        while todo:
            x, y = todo.pop()
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in left:
                    edge += 1
                elif q not in seen:
                    seen.add(q)
                    todo.append(q)
        out.append((len(seen), edge, start))
        left -= seen
    return tuple(sorted(out)), sum(x[1] for x in out)


def cue_gap(r):
    cells = {(b, n) for b, t, n in r}
    opts = [
        (-(z - x + 1) * (w - y + 1), (x, y, z, w))
        for x, y, z, w in product(B, V, B, V)
        if x <= z and y <= w and not any(x <= b <= z and y <= n <= w for b, n in cells)
    ]
    a, p = min(opts)
    return -a, p, sum(s == a for s, q in opts)


def cue_hub(r):
    opts = []
    for p in combinations(product(B, V), 2):
        d = [
            min((abs(b - x) + abs(n - y), i) for i, (x, y) in enumerate(p))
            for b, t, n in r
        ]
        opts.append(
            (
                max((s for s, i in d), default=0),
                sum(s for s, i in d),
                p,
                tuple(sum(i == j for s, i in d) for j in (0, 1)),
            )
        )
    m, s, p, u = min(opts)
    return p, m, s, u


def cue_stair(r):
    c = Counter((b, n) for b, t, n in r)
    opts = []
    for p in combinations(range(9), 3):
        x, y = 0, 1
        s = c[x, y]
        for i in range(9):
            x += i in p
            y += i not in p
            s += c[x, y]
        opts.append((-s, "".join("D" if i in p else "R" for i in range(9))))
    s, p = min(opts)
    return -s, sum(a == s for a, q in opts), p


def cue_span(r):
    points = []
    counts = [0] * len(r)
    for i, (x, t, y) in enumerate(r):
        for j, (a, u, b) in enumerate(r):
            if t != "L" and u == "L" and a <= x <= a + 2 and y <= b <= y + x + 1:
                points.append((x, b))
                counts[i] += 1
                counts[j] += 1
    return len(points), tuple(sorted(set(points))), tuple(counts)


def cue_oscillate(r):
    a = [0]
    for b, t, n in r:
        a.append(0 if t == "L" else a[-1] + (n if t == "H" else -n))
    d = max([0] + [a[i] - a[j] for i, j in blocks(r)])
    return (
        d,
        tuple((i - 1, j - 1) for i, j in blocks(r) if d and a[i] - a[j] == d),
        tuple(i for i in range(len(r)) if a[i] * a[i + 1] < 0),
    )


def cue_template(r):
    a = values(r)
    opts = []
    for k in range(1, 5):
        p = tuple(max(V, key=a[i::k].count) for i in range(k))
        bad = tuple(i for i, x in enumerate(a) if x != p[i % k])
        opts.append((k + len(bad), k, p, bad))
    c, _, p, q = min(opts)
    return c, p, q


def cue_mask(r):
    c = Counter()
    good = []
    for i in range(len(r)):
        a, b = 7, 0
        for j in range(i, len(r)):
            a &= r[j][2]
            b |= r[j][2]
            c[a, b] += 1
            if (a, b) == (0, 7):
                good.append((j - i, i, j + 1))
    return tuple(sorted((*k, v) for k, v in c.items())), min(good, default=(0,))[1:]


def cue_rank(r):
    p = list(B)
    a = [0] * 4
    best = [4] * 4
    out = []
    for b, t, n in r:
        a[b] += n
        q = sorted(p, key=a.__getitem__, reverse=True)
        out.append(sum(q.index(x) > q.index(y) for x, y in combinations(p, 2)))
        p = q
        best = [min(best[x], p.index(x) + 1) for x in B]
    return tuple(p), tuple(out), tuple(best if r else a)


def cue_chain(r):
    paths = []
    for i, (b, t, n) in enumerate(r):
        p = next(
            (paths[j] for j in reversed(range(i)) if r[j][1] != t and n % r[j][2] == 0),
            (),
        )
        paths.append(p + (i,))
    return (
        tuple(p[-2] if len(p) > 1 else -1 for p in paths),
        tuple(sum(i in p[:-1] for p in paths) for i in range(len(r))),
        min(paths, key=lambda p: (-len(p), p), default=()),
    )


def cue_runoff(r):
    a = [0] * 4
    w = []
    sent = 0
    for b, t, n in r:
        for k in B:
            x = (b + k) % 4
            q = min(n, 2 + 2 * x - a[x])
            n -= q
            a[x] += q
            if k < 3:
                sent += n
        w.append(n)
        if t == "H":
            a = [max(0, x - 1) for x in a]
    return tuple(w), sent, tuple(a)


def cue_round(r):
    a = [sum(n for x, t, n in r if x == b) for b in B]
    s = sum(a)
    f = [17 * x // s if s else 0 for x in a]
    p = sorted(B, key=lambda b: -(17 * a[b] % s))[: 17 - sum(f)] if s else []
    for b in p:
        f[b] += 1
    return tuple(f), tuple(p), tuple(x * s - 17 * y for x, y in zip(f, a))


def cue_distort(r):
    costs = []
    for i in range(len(r)):
        cost = 0
        for b in B:
            a = [n for x, t, n in r[:i] + r[i + 1 :] if x == b]
            cost += sum(abs(x - y) for x, y in zip(a, a[1:]))
        costs.append(cost)
    return (
        min(costs, default=0),
        tuple(i for i, x in enumerate(costs) if x == min(costs)),
        max(costs, default=0),
    )


def cue_front(r):
    dom = [
        {j for j, (x, u, y) in enumerate(r) if x >= b and y >= n and (x, y) != (b, n)}
        for b, t, n in r
    ]
    left = set(range(len(r)))
    layers = []
    while left:
        p = tuple(sorted(i for i in left if not left & dom[i]))
        layers.append(p)
        left -= set(p)
    return (
        tuple(layers),
        tuple(
            next(k + 1 for k, p in enumerate(layers) if i in p) for i in range(len(r))
        ),
        sum(map(len, dom)),
    )


def cue_insert(r):
    def build(a):
        if len(a) < 2:
            return {a}
        if a[0] == a[-1]:
            return {a[:1] + p + a[-1:] for p in build(a[1:-1])}
        opts = {a[:1] + p + a[:1] for p in build(a[1:])} | {
            a[-1:] + p + a[-1:] for p in build(a[:-1])
        }
        m = len(min(opts, key=len))
        return {p for p in opts if len(p) == m}

    opts = build(values(r))
    return len(min(opts)) - len(r), min(opts), len(opts)


REPORTS = tuple(v for k, v in globals().items() if k.startswith("cue_"))


def samples():
    for spec in (
        "",
        "0D1",
        "3L7",
        "2H4",
        "0D3 0D3 0D3 0D3",
        "1D5 1D6 1H2 1L2 1D1 1H6 1H5 1D2",
        "0D7 1D7 2D7 3D7 0L7 1H7 2L7",
        "0D1 1H2 2L3 3D4 2L5 1H6 0D7",
        "1D1 2D3 3H3 1L2 2L7 3L1",
        "3D5 0D2 2H3 0L2 2H2 3D5 3H1 3D1 3L1",
        "0D1 0D2 0D3 0D4 0H2 0L1 0D7 0L1",
        "3L1 1L1 2L1 3L1 1L1 2L1",
    ):
        yield [(int(s[0]), s[1], int(s[2])) for s in spec.split()]
    rng = Random(89317)
    for i in range(20):
        yield [(rng.choice(B), rng.choice(T), rng.choice(V)) for _ in range(3 + i % 10)]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

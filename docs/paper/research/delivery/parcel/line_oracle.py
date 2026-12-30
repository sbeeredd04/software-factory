"""Independent expected values for Parcel sorting stations."""

from collections import Counter
from random import Random

KEYS = (1, 2, 3, 4)


def spans(a):
    return ((i, j) for i in range(len(a)) for j in range(i + 1, len(a) + 1))


def line_manifest(rows):
    loc = {}
    sent = done = 0
    for k, op, n in rows:
        if op == "R":
            loc.setdefault(n, k)
        elif op == "S" and n in loc and loc[n] != k:
            loc[n] = k
            sent += 1
        elif op == "T" and loc.get(n) == k:
            del loc[n]
            done += 1
    return sent, done, tuple(sorted(loc.items()))


def line_belts(rows):
    belts = {k: [] for k in KEYS}
    out = []
    for k, op, n in rows:
        q = belts[k]
        if op == "R":
            q.insert(0, n)
        elif op == "S":
            q.append(n)
        elif q:
            out.append(q.pop(0 if q[0] <= q[-1] else -1))
    return tuple(out), tuple(map(tuple, belts.values()))


def line_dispatch(rows):
    pending = {}
    out = []

    def order(i):
        return -pending[i], i

    for i, (k, op, n) in enumerate(rows):
        if op == "R":
            pending[i] = n
        elif op == "S":
            for j in pending:
                if rows[j][0] == k:
                    pending[j] += n
        elif pending:
            j = min(pending, key=order)
            out.append(j)
            del pending[j]
    return tuple(out), tuple(sorted(pending, key=order))


def line_turnstile(rows):
    skip = dict.fromkeys(KEYS, 0)
    yes = no = 0
    for k, op, n in rows:
        if op == "R":
            skip[k] = n
        elif op == "T":
            skip[k] = 0
        elif skip[k]:
            no += n
            skip[k] -= 1
        else:
            yes += n
    return no, yes, tuple(skip.values())


def line_carousel(rows):
    q, out, bad = [], [], 0
    for i, (k, op, n) in enumerate(rows):
        if op == "R":
            q.append(n)
        elif op == "S":
            for _ in range(n):
                if q:
                    q.append(q.pop(0))
        elif n in q:
            q.remove(n)
            out.append(i)
        else:
            bad += 1
    return tuple(q), tuple(out), bad


def line_route(rows):
    dest = {k: k for k in KEYS}
    out = []
    for k, op, n in rows:
        if op == "R":
            dest[k] = 1 + (n - 1) % 4
        elif op == "S":
            dest[k] = k
        else:
            for _ in range(n):
                k = dest[k]
            out.append(k)
    return tuple(out), tuple(dest.values())


def line_scales(rows):
    b = dict.fromkeys(KEYS, 0)
    out, z = [], set()
    for k, op, n in rows:
        if op == "R":
            b[k] = n
        elif op == "S":
            b[k] -= n
        else:
            x = max(0, n - b[k])
            if not x:
                z.add(k)
            out.append(x)
    return tuple(out), tuple(sorted(z)), sum(out)


def line_dock(rows):
    owner = end = bad = 0
    out = []
    for i, (k, op, n) in enumerate(rows):
        if op == "R":
            if i < end:
                bad += 1
            else:
                owner, end = k, i + n
                out.append(i)
        elif owner == k and i < end:
            end = i if op == "S" else end + n
    return tuple(out), bad, owner if len(rows) < end else 0


def line_rejects(rows):
    q, out = [], []
    for k, op, n in rows:
        if op == "R":
            q.append(n)
        elif op == "S":
            q = [x for x in q if x != n]
        else:
            for x in dict.fromkeys(q):
                out.append(x)
                q.remove(x)
    return tuple(out), tuple(q)


def line_weight(rows):
    cap = dict.fromkeys(KEYS, 5)
    load = dict.fromkeys(KEYS, 0)
    bad = spill = 0
    for k, op, n in rows:
        if op == "R":
            if load[k] + n <= cap[k]:
                load[k] += n
            else:
                bad += n
        elif op == "S":
            cap[k] = n
            spill += max(0, load[k] - n)
            load[k] = min(load[k], n)
        else:
            load[k] = 0
    return bad, spill, tuple(load.values())


def line_tags(rows):
    tags = {k: set() for k in KEYS}
    for k, op, n in rows:
        if op == "R":
            tags[k] ^= {n}
        elif op == "S":
            tags[k % 4 + 1] = tags[k].copy()
        else:
            for s in tags.values():
                s.discard(n)
    c = Counter(x for s in tags.values() for x in s)
    return tuple(tuple(sorted(s)) for s in tags.values()), tuple(
        sorted(x for x in c if c[x] >= 2)
    )


def line_buffer(rows):
    q, out, bad = [], [], 0
    for k, op, n in rows:
        if op == "T":
            del q[-n:]
        elif op == "S" and len(q) == 3:
            bad += 1
        else:
            q.append(n)
            if len(q) > 3:
                out.append(q.pop(0))
    return tuple(out), bad, tuple(q)


def line_override(rows):
    rates = {k: [1] for k in KEYS}
    cost = 0
    for k, op, n in rows:
        if op == "R":
            rates[k].append(n)
        elif op == "S" and len(rates[k]) > 1:
            rates[k].pop()
        elif op == "T":
            cost += n * rates[k][-1]
    return (
        cost,
        tuple(s[-1] for s in rates.values()),
        sum(len(s) - 1 for s in rates.values()),
    )


def line_repeat(rows):
    last = {k: {} for k in KEYS}
    out, ok = [], []
    for i, (k, op, n) in enumerate(rows):
        if op == "S":
            last[k].pop(n, None)
        elif op == "T":
            last[k].clear()
        elif last[k].get(n, -4) >= i - 3:
            out.append(i)
        else:
            last[k][n] = i
            ok.append(n)
    return tuple(out), len(ok), len(set(ok))


def line_tickets(rows):
    wait = {}
    nxt = 1
    out = []
    bad = 0
    for k, op, n in rows:
        if op == "R":
            for _ in range(n):
                wait[nxt] = k
                nxt += 1
        else:
            for x in [x for x in wait if op == "T" or wait[x] == k][:n]:
                del wait[x]
                if op == "T":
                    out.append(x)
                else:
                    bad += 1
    return tuple(out), bad, tuple(wait)


def line_target(rows):
    a = [n for k, o, n in rows]
    p = [(i, j) for i, j in spans(a) if sum(a[i:j]) == 12]
    return tuple(p), len({x for i, j in p for x in range(i, j)})


def line_weave(rows):
    a = [n for k, o, n in rows]
    good = []
    for i, j in spans(a):
        d = [a[x] - a[x - 1] for x in range(i + 1, j)]
        if all(d) and all(x * y < 0 for x, y in zip(d, d[1:])):
            good.append((j - i, i))
    m = max((d for d, i in good), default=0)
    return m, tuple(i for d, i in good if d == m)


def line_heavier(rows):
    d = [
        next((j - i for j in range(i + 1, len(rows)) if rows[j][2] > n), 0)
        for i, (k, o, n) in enumerate(rows)
    ]
    return tuple(d), d.count(0)


def line_reserve(rows):
    a = [(0, 0, ()), (0, 0, ())]
    for i, (k, o, n) in enumerate(rows):
        s, d, p = a[-2]
        a.append(min(a[-1], (s - n, d + 1, p + (i,))))
    s, d, p = a[-1]
    return -s, p


def line_disorder(rows):
    c = dict.fromkeys(KEYS, 0)
    dist = 0
    for j, (k, o, n) in enumerate(rows):
        for i, (x, y, z) in enumerate(rows[:j]):
            if x != k and z > n:
                c[x] += 1
                dist += j - i
    return sum(c.values()), dist, tuple(c.values())


def line_lanes(rows):
    ends = [0, 0]
    out = []
    delay = 0
    for i, (k, o, n) in enumerate(rows):
        start, j = min((max(t, i), j) for j, t in enumerate(ends))
        delay += start - i
        ends[j] = start + n
        out.append(j + 1)
    return tuple(out), delay, tuple(ends)


def line_flood(rows):
    a = [n for k, o, n in rows]
    space = [min(max(a[: i + 1]), max(a[i:])) - n for i, n in enumerate(a)]
    return sum(space), tuple(i for i, x in enumerate(space) if x)


def line_pallet(rows):
    a = [n for k, o, n in rows]
    p, i, d, h = min(
        ((-(j - i) * min(a[i:j]), i, j - i, min(a[i:j])) for i, j in spans(a)),
        default=(0, -1, 0, 0),
    )
    return -p, i, d, h


def line_zones(rows):
    a = sorted({x for k, o, n in rows for x in range(n, n + k)})
    out = []
    for x in a:
        if out and out[-1][1] == x - 1:
            out[-1] = out[-1][0], x
        else:
            out.append((x, x))
    return tuple(out), len(a), a[-1] - a[0] + 1 - len(a) if a else 0


def line_components(rows):
    groups = [{k} for k in KEYS]
    seen = {k: {n for x, o, n in rows if x == k} for k in KEYS}
    c = 0
    for k in KEYS:
        for j in range(1, k):
            if seen[k] & seen[j]:
                c += 1
                a, b = [next(g for g in groups if x in g) for x in (k, j)]
                if a != b:
                    a.update(b)
                    groups.remove(b)
    return tuple(sorted(tuple(sorted(g)) for g in groups)), c


def line_circle(rows):
    a = tuple(n for k, o, n in rows)
    r = [a[i:] + a[:i] for i in range(len(a))]
    m = min(r, default=())
    return m, tuple(i for i, v in enumerate(r) if v == m)


def line_record(rows):
    b, t = dict.fromkeys(KEYS, 0), dict.fromkeys(KEYS, 0)
    out = []
    for k, o, n in rows:
        b[k] += n
        j = max(KEYS, key=b.get)
        t[j] += 1
        if not out or out[-1] != j:
            out.append(j)
    return tuple(out), tuple(t.values())


def line_jump(rows):
    p = [(0,)] if rows else [()]
    for i in range(1, len(rows)):
        p.append(
            min(
                (v for j, v in enumerate(p) if j + rows[j][2] >= i),
                key=lambda v: (len(v), v),
            )
            + (i,)
        )
    return max(0, len(p[-1]) - 1), p[-1]


def line_reorder(rows):
    p = sorted(range(len(rows)), key=lambda i: (rows[i][0], -rows[i][2]))
    return (
        tuple(p),
        sum(x > y for i, y in enumerate(p) for x in p[:i]),
        sum(i == x for i, x in enumerate(p)),
    )


def line_balance(rows):
    a = [n for k, o, n in rows]
    good = []
    for i in range(len(a)):
        b = a[:i] + a[i + 1 :]
        if sum(b[::2]) == sum(b[1::2]):
            good.append(i)
    return tuple(good), sum(a[i] for i in good)


REPORTS = (
    line_manifest,
    line_belts,
    line_dispatch,
    line_turnstile,
    line_carousel,
    line_route,
    line_scales,
    line_dock,
    line_rejects,
    line_weight,
    line_tags,
    line_buffer,
    line_override,
    line_repeat,
    line_tickets,
    line_target,
    line_weave,
    line_heavier,
    line_reserve,
    line_disorder,
    line_lanes,
    line_flood,
    line_pallet,
    line_zones,
    line_components,
    line_circle,
    line_record,
    line_jump,
    line_reorder,
    line_balance,
)


def samples():
    for spec in (
        "",
        "1R2",
        "2S7",
        "3T4",
        "1R6 2R6 1R6 2R6",
        "4R3 4R1 4R2 4R1 4R3 4T1 4S2 4T4",
        "2R4 1S4 1T4 4R4 2R4 1S4 4T4 1T4",
        "3R1 4S2 1T3 2R4 3S5 4T6 1R7 2S8 3T9",
        "1R2 2R3 3R1 4R4 1T9 2S3 1T2 4T4 3T1",
        "1R4 1R4 1R4 1R4 1R4 1S4 1R4 1T4 1R4",
        "2R9 2T4 3S5 4R1 4T8 4S1 4T8 3T7 1R2 1T5",
        "2S9 1S8 2S7 4S6 1S5 1S4 2S3 3S2 2S1",
        "1R1 2R1 3R1 4S1 4R2 4T1 3T1 2T1 1T1",
        "3R5 3S2 3R2 3T1 1T9 4R1 1S2 4T3",
        "4R9 4R3 4S7 4R3 4T2 4S5 4T4 1S2",
        "2R3 1R1 1R3 1R8 1S4 3R3 1T3 2T3 2T9",
    ):
        yield [(int(s[0]), s[1], int(s[2:])) for s in spec.split()]
    rng = Random(4721)
    for size in range(3, 30):
        yield [
            (rng.choice(KEYS), rng.choice("RST"), rng.randint(1, 9))
            for _ in range(size)
        ]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

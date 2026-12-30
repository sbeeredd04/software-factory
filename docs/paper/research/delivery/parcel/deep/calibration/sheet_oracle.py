"""Expected results for paper cutting."""

from itertools import combinations, chain, groupby
from math import gcd
from random import Random
from functools import cache


def subsets(a):
    return chain.from_iterable(
        combinations(range(len(a)), k) for k in range(len(a) + 1)
    )


def vals(a, p):
    return tuple(a[i] for i in p)


def best(d, fn=min):
    v = fn(d.values(), default=0)
    return v, tuple(sorted(k for k in d if d[k] == v))


def sheet_strip(a):
    s, p = min(
        ((-sum(vals(a, p)), p) for p in subsets(a) if sum(vals(a, p)) + len(p) <= 19),
        key=lambda x: (x[0], len(x[1]), x[1]),
    )
    return -s, p, 18 + s - max(0, len(p) - 1)


def sheet_twins(a):
    d, p = min(
        (abs(sum(a) - 2 * sum(vals(a, p))), p)
        for p in subsets(a)
        if abs(len(a) - 2 * len(p)) <= 1
    )
    return d, p, tuple(i for i in range(len(a)) if i not in p)


def sheet_rack(a):
    @cache
    def run(i, b):
        if i == len(a):
            return len(b), (), b
        opts = []
        for j, x in enumerate(b + (12,)):
            if x >= a[i]:
                n, p, r = run(i + 1, b[:j] + (x - a[i],) + b[j + 1 :])
                opts.append((n, (j,) + p, r))
        return min(opts)

    return run(0, ())


def sheet_splice(a):
    opts = []
    for p in subsets(a[:-1]):
        p = p + ((len(a) - 1,) if a else ())
        t = tuple(sum(a[i + 1 : j + 1]) for i, j in zip((-1,) + p, p))
        if max(t, default=0) <= 14:
            opts.append((sum((14 - x) ** 2 for x in t), p, t))
    return min(opts)


def sheet_blade(a):
    @cache
    def run(i, j):
        opts = []
        for k in range(i + 1, j):
            x, p = run(i, k)
            y, q = run(k, j)
            opts.append((x + y + sum(a[i:j]), (sum(a[:k]),) + p + q))
        return min(opts, default=(0, ()))

    return run(0, len(a))


def sheet_press(a):
    b = sorted((x, i) for i, x in enumerate(a))
    p = []
    s = 0
    while len(b) > 1:
        x, i = b.pop(0)
        y, j = b.pop(0)
        b.append((x + y, len(a) + len(p)))
        b.sort()
        s += x + y
        p.append((i, j))
    return s, tuple(p)


def sheet_guard(a):
    s, p = best(
        {
            p: sum(vals(a, p))
            for p in subsets(a)
            if all(j - i not in (1, len(a) - 1) for i, j in combinations(p, 2))
        },
        max,
    )
    return s, len(p), p[0]


def sheet_mirror(a):
    d = {}
    for p in subsets(a):
        t = tuple(x for i, x in enumerate(a) if i not in p)
        if t == t[::-1]:
            d[p] = t
    _, p = best({k: len(k) for k in d})
    return p[0], d[p[0]], len(p)


def sheet_zigzag(a):
    d = {}
    for p in subsets(a):
        t = vals(a, p)
        e = [x - y for x, y in zip(t, t[1:])]
        if 0 not in e and all(x * y < 0 for x, y in zip(e, e[1:])):
            d[p] = len(p), sum(t)
    (_, s), p = best(d, max)
    return p[0], s, len(p)


def sheet_repeat(a):
    n = len(a)
    for k in range(n // 2, 0, -1):
        p = tuple(
            (i, j)
            for i, j in combinations(range(n - k + 1), 2)
            if j - i >= k and a[i : i + k] == a[j : j + k]
        )
        if p:
            return k, p, sum(a[p[0][0] : p[0][0] + k])
    return 0, (), 0


def blocks(a):
    return combinations(range(len(a) + 1), 2)


def sheet_contrast(a):
    s, p = best({(i, j - 1): min(a[i:j]) * (j - i) for i, j in blocks(a)}, max)
    return s, p, len({min(a[i : j + 1]) for i, j in p})


def sheet_fold(a):
    from itertools import zip_longest

    d = {
        i: [abs(x - y) for x, y in zip_longest(a[:i][::-1], a[i:], fillvalue=0)]
        for i in range(1, len(a))
    }
    s, p = best({i: sum(t) for i, t in d.items()})
    return s, p, tuple(d[i].count(0) for i in p)


def sheet_loop(a):
    opts = [
        (-sum((a + a)[i : i + k]), k, i)
        for i in range(len(a))
        for k in range(1, len(a) + 1)
        if sum((a + a)[i : i + k]) <= 16
    ]
    s, k, _ = min(opts, default=(0, 0, 0))
    return -s, k, tuple(i for x, y, i in opts if (x, y) == (s, k))


def sheet_seam(a):
    d = {
        (i, j): (sum(a[:i]), sum(a[i:j]), sum(a[j:]))
        for i, j in combinations(range(1, len(a)), 2)
    }
    s, p = best({k: max(t) - min(t) for k, t in d.items()})
    return s, p, max((d[k][1] for k in p), default=0)


def sheet_knots(a):
    def run(i, j):
        if i >= j:
            return [()]
        r = run(i + 1, j)
        for k in range(i + 1, j):
            if a[i] + a[k] == 10:
                r.extend(
                    ((i, k),) + p + q for p in run(i + 1, k) for q in run(k + 1, j)
                )
        return r

    s, p = best({p: len(p) for p in run(0, len(a))}, max)
    return s, p[0], len(p)


def sheet_sort(a):
    b = list(range(len(a)))
    p = []
    s = 0
    for i in range(len(a)):
        j = min(range(i, len(a)), key=lambda k: a[b[k]])
        if j > i:
            p.append((i, j))
            s += sum(vals(a, b[i : j + 1]))
            b[i : j + 1] = b[i : j + 1][::-1]
    return tuple(p), tuple(b), s


def sheet_scrap(a):
    b = list(range(len(a)))
    p = []
    while True:
        r = tuple(
            i for _, g in groupby(b, a.__getitem__) if len(t := list(g)) > 1 for i in t
        )
        if not r:
            return tuple(p), tuple(b), sum(a) - sum(vals(a, b))
        p.append(r)
        b = [i for i in b if i not in r]


def sheet_crush(a):
    b = []
    p = []
    m = 0
    for x in a:
        b.append(x)
        n = len(b)
        m = max(m, n)
        while len(b) > 1 and abs(b[-1] - b[-2]) <= 1:
            b.append(b.pop() + b.pop())
        p.append(n - len(b))
    return tuple(b), tuple(p), m


def sheet_bins(a):
    b = [0] * 3
    p = []
    r = []
    for x in a:
        i = max(range(3), key=lambda j: (b[j] + x <= 12, b[j]))
        if b[i] + x > 12:
            r.append(b[i])
            b[i] = 0
        b[i] += x
        p.append(i)
    return tuple(p), tuple(r), tuple(b)


def sheet_trim(a):
    b = a
    p = []
    while sum(b) > 12:
        p.append(tuple(i for i, x in enumerate(b) if x == 1))
        b = [max(x - 1, 0) for x in b]
    return tuple(b), tuple(p), sum(a) - sum(b)


def sheet_window(a):
    d, p = best(
        {
            (i, j): j - i
            for i, j in blocks(a)
            if all(a[i:j].count(x) * 2 >= a.count(x) for x in a)
        }
    )
    return d, tuple(i for i, j in p), min((sum(a[i:j]) for i, j in p), default=0)


def sheet_lanes(a):
    b = []
    for i, x in enumerate(a):
        j = max(
            (j for j, t in enumerate(b) if a[t[-1]] < x),
            key=lambda j: a[b[j][-1]],
            default=len(b),
        )
        if j == len(b):
            b.append(())
        b[j] += (i,)
    return (tuple(b),) + best({j: sum(vals(a, t)) for j, t in enumerate(b)}, max)


def sheet_water(a):
    d = [min(max(a[: i + 1]), max(a[i:])) - x for i, x in enumerate(a)]
    p = tuple(
        (t[0], t[-1])
        for k, g in groupby(range(len(a)), lambda i: d[i] > 0)
        if k
        for t in [list(g)]
    )
    return sum(d), p, max((sum(d[i : j + 1]) for i, j in p), default=0)


def sheet_offset(a):
    b = [tuple(a[i:] + a[:i]) for i in range(len(a))]
    s, p = best(
        {i: sum(abs(x - y) for x, y in zip(a, t)) for i, t in enumerate(b)}, max
    )
    return s, p, len(set(vals(b, p)))


def sheet_drift(a):
    n = len(a)
    d = {
        i: next((j for j in range(1, n) if (a + a)[i + j] > x), 0)
        for i, x in enumerate(a)
    }
    return (tuple((i + j) % n if j else -1 for i, j in d.items()),) + best(
        {i: j for i, j in d.items() if j}, max
    )


def sheet_gauge(a):
    if not a:
        return 0, (), ()
    s, _, p = min(
        (sum(min(abs(x - y) for y in p) for x in a), k, p)
        for k in (1, 2)
        for p in combinations(sorted(set(a)), k)
    )
    t = [min(p, key=lambda y: abs(x - y)) for x in a]
    return s, p, tuple(t.count(y) for y in p)


def sheet_stack(a):
    def run(p):
        if not p:
            return (), (), 0
        i = p[0]
        x, left, h = run([j for j in p[1:] if a[j] < a[i]])
        y, r, k = run([j for j in p[1:] if a[j] >= a[i]])
        return x + y + (i,), left + r or (i,), 1 + max(h, k)

    return run(list(range(len(a))))


def sheet_route(a):
    if not a:
        return 0, 0, ()
    d = {}
    for q in subsets(a[1:-1]):
        p = (0,) + tuple(i + 1 for i in q) + ((len(a) - 1,) if len(a) > 1 else ())
        if all(j - i <= 3 for i, j in zip(p, p[1:])):
            d[p] = sum(abs(a[i] - a[j]) + j - i - 1 for i, j in zip(p, p[1:]))
    s, p = best(d)
    return s, len(p), p[0]


def sheet_weld(a):
    def groups(skip):
        b = set(range(len(a))) - {skip}
        while b:
            t = {min(b)}
            while u := {i for i in b - t if any(gcd(a[i], a[j]) > 1 for j in t)}:
                t.update(u)
            b -= t
            yield tuple(sorted(t))

    p = tuple(groups(-1))
    return (
        p,
        max((sum(vals(a, t)) for t in p), default=0),
        tuple(i for i in range(len(a)) if len(list(groups(i))) > len(p)),
    )


def sheet_stamp(a):
    @cache
    def run(n, m):
        if not n:
            return [()]
        return [(i,) + p for i in set(a) if m <= i <= n for p in run(n - i, i)]

    s, p = best({p: len(p) for p in run(23, 1)})
    return s, len(p), min(p, default=())


REPORTS = tuple(v for k, v in globals().items() if k.startswith("sheet_"))


def samples():
    r = Random(197)
    for s in (
        "",
        "1",
        "9",
        "555555555",
        "1991",
        "1234321",
        "919191919",
        "2332442",
        "123456789",
        "987654321",
        "111111111",
        "224488",
        "3981776",
    ):
        yield list(map(int, s))
    for i in range(23):
        yield [r.randint(1, 9) for _ in range(3 + i % 7)]


def cases():
    for f in REPORTS:
        for a in samples():
            yield f.__name__, a, f(a)

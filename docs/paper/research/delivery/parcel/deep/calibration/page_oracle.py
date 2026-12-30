"""Independent expected values for Page composition."""

from collections import Counter
from functools import cache
from itertools import combinations, groupby
from random import Random


def page_wrap(a):
    @cache
    def best(i):
        if i == len(a):
            return 0, ()
        choices = []
        for j in range(i + 1, len(a) + 1):
            gap = 10 - len(" ".join(a[i:j]))
            if gap < 0:
                break
            cost, ends = best(j)
            choices.append((gap**2 + cost, (j,) + ends))
        return min(choices)

    return best(0)


def page_chain(a):
    paths = [()]
    for i, w in enumerate(a):
        paths.extend([p + (i,) for p in paths if not p or a[p[-1]][-1] == w[0]])
    p = min(paths, key=lambda p: (-len(p), -sum(len(a[i]) for i in p), p))
    return p, tuple(a[i] for i in p)


def page_repeat(a):
    s = "".join(a)
    found = []
    for i, j in combinations(range(len(s)), 2):
        n = 0
        while i + n < j and j + n < len(s) and s[i + n] == s[j + n]:
            n += 1
        if n:
            found.append((-n, s[i : i + n], i, j))
    return min(found, default=(0, "", -1, -1))[1:]


def page_mirror(a):
    s = "".join(a)
    d = [(0, ())]
    for j in range(1, len(s) + 1):
        d.append(
            min(
                (d[i][0] + 1, d[i][1] + (s[i:j],))
                for i in range(j)
                if s[i:j] == s[i:j][::-1]
            )
        )
    return d[-1]


def page_proof(a):
    def distance(s, t):
        row = list(range(len(t) + 1))
        for i, c in enumerate(s):
            prev, row = row, [i + 1]
            for j, x in enumerate(t):
                row.append(min(prev[j] + (x != c), row[-1] + 1, prev[j + 1] + 1))
        return row[-1]

    out = []
    for i in range(1, len(a)):
        d, k = min((distance(a[i], a[j]), -j) for j in range(i))
        out.append((-k, d))
    return tuple(out), sum(d for _, d in out)


def page_rotors(a):
    groups = {}
    for i, w in enumerate(a):
        key, k = min((w[j:] + w[:j], j) for j in range(len(w)))
        groups.setdefault(key, []).append((i, k))
    return tuple((k, *map(tuple, zip(*g))) for k, g in groups.items())


def page_slugs(a):
    s = ""
    skips = []
    for i, w in enumerate(a):
        if w in s:
            skips.append(i)
            continue
        choices = [s + w[n:] for n in range(len(w) + 1) if s.endswith(w[:n])]
        choices += [w[:n] + s for n in range(len(w) + 1) if s.startswith(w[n:])]
        s = min(choices, key=lambda x: (len(x), x))
    return s, tuple(skips)


def page_fonts(a):
    s = "".join(a)
    box = set()
    hits = 0
    ev = ""
    for i, c in enumerate(s):
        if c in box:
            hits += 1
        elif len(box) == 4:
            x = min(
                box, key=lambda x: (-s.index(x, i + 1) if x in s[i + 1 :] else -999, x)
            )
            box.remove(x)
            ev += x
        box.add(c)
    return hits, ev, "".join(sorted(box))


def page_rivers(a):
    scores = []
    prev = {}
    for i, w in enumerate(a):
        curr = {}
        for j, c in enumerate(w):
            opts = [(1, i, (j,))]
            for k, (n, r, p) in prev.items():
                if abs(k - j) <= 1 and a[i - 1][k] == c:
                    opts.append((n + 1, r, p + (j,)))
            curr[j] = min(opts, key=lambda x: (-x[0], x[1:]))
            scores.append(curr[j])
        prev = curr
    return min(scores, key=lambda x: (-x[0], x[1:]), default=(0, -1, ()))


def page_islands(a):
    grid = {(i, j): c for i, w in enumerate(a) for j, c in enumerate(w)}
    unseen = set(grid)
    out = []
    while unseen:
        start = min(unseen)
        q = [start]
        unseen.remove(start)
        edges = 0
        for i, j in q:
            for p in ((i + 1, j), (i - 1, j), (i, j - 1), (i, j + 1)):
                if grid.get(p) != grid[start]:
                    edges += 1
                elif p in unseen:
                    q.append(p)
                    unseen.remove(p)
        out.append((grid[start], len(q), edges, start))
    return tuple(sorted(out, key=lambda x: (-x[1], x[3])))


def page_cuts(a):
    s = "".join(a)
    opts = []
    for i, j in combinations(range(1, len(s)), 2):
        sets = map(set, (s[:i], s[i:j], s[j:]))
        opts.append(
            (
                sum(len(x & y) for x, y in combinations(sets, 2)),
                max(i, j - i, len(s) - j),
                i,
                j,
            )
        )
    best = min(opts, default=(0, 0))[:2]
    return *best, tuple(x[2:] for x in opts if x[:2] == best)


def page_rows(a):
    opts = []
    for n in range(len(a) + 1):
        for p in combinations(range(len(a)), n):
            diff = abs(len("".join(a)) - 2 * sum(len(a[i]) for i in p))
            opts.append(((diff, abs(len(a) - 2 * n)), p))
    score, p = min(opts)
    return score, p, tuple(i for i in range(len(a)) if i not in p)


def page_plates(a):
    @cache
    def best(ids):
        if not ids:
            return 0, 0, ()
        i, *tail = ids
        opts = [best(tuple(tail))]
        for j in tail:
            if len(a[i]) == len(a[j]) and sum(x != y for x, y in zip(a[i], a[j])) == 1:
                n, c, p = best(tuple(k for k in tail if k != j))
                opts.append((n - 1, c - len(a[i]), ((i, j),) + p))
        return min(opts)

    p = best(tuple(range(len(a))))[2]
    return p, tuple(i for i in range(len(a)) if all(i not in pair for pair in p))


def page_initials(a):
    out = []
    bad = set()
    for w in a:
        p = next(
            (
                w[:i]
                for i in range(1, len(w) + 1)
                if not any(x.startswith(w[:i]) for x in set(a) - {w})
            ),
            "",
        )
        out.append(p)
        if not p:
            bad.add(w)
    return tuple(out), tuple(sorted(bad)), sum(map(len, out))


def page_window(a):
    s = "".join(a)
    target = Counter({c: min(2, s.count(c)) for c in s})
    for n in range(1, len(s) + 1):
        starts = tuple(
            i for i in range(len(s) - n + 1) if not target - Counter(s[i : i + n])
        )
        if starts:
            return n, starts, min(s[i : i + n] for i in starts)
    return 0, (), ""


def page_codes(a):
    s = "".join(a)
    q = [(n, c, {c: ""}) for c, n in Counter(s).items()]
    while len(q) > 1:
        q.sort()
        (n, x, p), (m, y, r) = q[:2]
        q[:2] = [
            (
                n + m,
                "".join(sorted(x + y)),
                {c: str(b) + v for b, g in enumerate((p, r)) for c, v in g.items()},
            )
        ]
    d = {c: v or "0" for c, v in q[0][2].items()} if q else {}
    return tuple(sorted(d.items())), "".join(d[c] for c in s)


def page_dictionary(a):
    d = set("abcdefghijklmnopqrstuvwxyz")
    s = "".join(a)
    used = []
    added = []
    total = 0
    while s:
        w = max((w for w in d if s.startswith(w)), key=len)
        used.append(w)
        s = s[len(w) :]
        if s:
            added.append(w + s[0])
            d.add(added[-1])
        total += len(d)
    return tuple(used), tuple(added), total


def page_bleed(a):
    s = "".join(a)
    rounds = []
    while True:
        runs = ["".join(g) for _, g in groupby(s)]
        gone = tuple(r for r in runs if len(r) > 1)
        if not gone:
            return s, tuple(rounds), sum(map(len, a)) - len(s)
        rounds.append(gone)
        s = "".join(r for r in runs if len(r) == 1)


def page_probes(a):
    out = []
    for i, w in enumerate(a):
        opts = []
        for j, k in combinations(range(len(w) + 1), 2):
            p = w[j:k]
            if not any(p in x for x in a[:i] + a[i + 1 :]):
                opts.append(
                    (len(p), -sum(w.startswith(p, t) for t in range(len(w))), j, p)
                )
        _, n, j, p = min(opts, default=(0, 0, -1, ""))
        out.append((p, j, -n))
    return tuple(out)


def page_glue(a):
    a = a[:]
    trace = []
    while True:
        options = []
        for i, (x, y) in enumerate(zip(a, a[1:])):
            for n in range(1, len(y) + 1):
                if x.endswith(y[:n]):
                    options.append((-n, len(x) + len(y) - n, i))
        if not options:
            return tuple(a), tuple(trace)
        n, _, i = min(options)
        trace.append((i, -n))
        a[i : i + 2] = [a[i] + a[i + 1][-n:]]


def page_strips(a):
    opts = []
    for i, j in combinations(range(len(a) + 1), 2):
        for x, y in combinations(range(min(map(len, a[i:j])) + 1), 2):
            if all(len(set(w[x:y])) == y - x for w in a[i:j]):
                opts.append((-(j - i) * (y - x), i, x, j - i, y - x))
    n, *rest = min(opts, default=(0, -1, -1, 0, 0))
    return -n, *rest


def page_ladder(a):
    neighbors = {w: {w[:i] + w[i + 1 :] for i in range(len(w))} & set(a) for w in a}
    for w in neighbors:
        for x in list(neighbors[w]):
            neighbors[x].add(w)

    def distances(w):
        d = {w: 0}
        q = [w]
        for x in q:
            for y in neighbors[x] - d.keys():
                q.append(y)
                d[y] = d[x] + 1
        return d

    unseen = set(a)
    out = []
    while unseen:
        group = tuple(sorted(distances(min(unseen))))
        unseen.difference_update(group)
        out.append(
            (
                group,
                sum(len(neighbors[w]) for w in group) // 2,
                max(max(distances(w).values()) for w in group),
            )
        )
    return tuple(out)


def page_centers(a):
    def subseqs(w):
        parts = {""}
        for c in w:
            parts |= {x + c for x in parts}
        return parts

    seq = tuple(
        min(subseqs(x) & subseqs(y), key=lambda w: (-len(w), w))
        for x, y in zip(a, a[1:])
    )
    return (
        seq,
        sum(map(len, seq)),
        tuple(i for i, x in enumerate(seq) if len(x) == max(map(len, seq))),
    )


def page_ink(a):
    target = set("".join(a))
    for n in range(len(a) + 1):
        opts = [
            (sum(len(a[i]) for i in p), p)
            for p in combinations(range(len(a)), n)
            if set().union(*(a[i] for i in p)) == target
        ]
        if opts:
            cost, p = min(opts)
            order = ""
            for i in p:
                order += "".join(sorted(set(a[i]) - set(order)))
            return p, order, sum(c == cost for c, _ in opts)


def page_bundle(a):
    b = [(i, i + 1, len(w)) for i, w in enumerate(a)]
    depths = [0] * len(a)
    trace = []
    cost = 0
    while len(b) > 1:
        n, _, i = min(
            (x[2] + y[2], abs(x[2] - y[2]), i) for i, (x, y) in enumerate(zip(b, b[1:]))
        )
        left, m, _ = b[i]
        r = b[i + 1][1]
        trace.append((m, r))
        cost += n
        for j in range(left, r):
            depths[j] += 1
        b[i : i + 2] = [(left, r, n)]
    return cost, tuple(trace), tuple(depths)


def page_sorter(a):
    p = list(range(len(a)))
    counts = []
    while [a[i] for i in p] != sorted(a):
        count = 0
        for i in range(len(counts) % 2, len(a) - 1, 2):
            if a[p[i]] > a[p[i + 1]]:
                p[i], p[i + 1] = p[i + 1], p[i]
                count += 1
        counts.append(count)
    return (
        tuple(counts),
        tuple(p),
        max((abs(i - j) for i, j in enumerate(p)), default=0),
    )


def page_tiles(a):
    out = []
    for i, w in enumerate(a):
        paths = [[] for _ in range(len(w) + 1)]
        paths[0] = [()]
        for j in range(len(w)):
            for x in set(a[:i]):
                if w.startswith(x, j):
                    paths[j + len(x)].extend(p + (x,) for p in paths[j])
        choices = [p for p in paths[-1] if len(p) > 1]
        out.append((len(choices), min(choices, key=lambda p: (len(p), p), default=())))
    return tuple(out)


def page_blocks(a):
    valid = {}
    for i, j in combinations(range(len(a) + 1), 2):
        counts = Counter("".join(a[i:j]))
        odd = "".join(c for c, n in counts.items() if n % 2)
        if len(odd) < 2:
            half = "".join(c * (counts[c] // 2) for c in sorted(counts))
            valid[i, j] = half + odd + half[::-1]
    return tuple(
        (i, j, w)
        for (i, j), w in valid.items()
        if not any(x <= i and y >= j and y - x > j - i for x, y in valid)
    )


def page_cycles(a):
    s = "".join(a)
    order = sorted(range(len(s)), key=lambda i: s[i:] + s[:i])
    out = "".join(s[i - 1] for i in order)
    return (
        out,
        order.index(0) if s else -1,
        tuple((c, len(list(g))) for c, g in groupby(out)),
    )


def page_gutters(a):
    @cache
    def best(i, prev):
        if i == len(a):
            return 0, 0, ()
        opts = []
        for j in range(i + 1, len(a) + 1):
            s = " ".join(a[i:j])
            if len(s) > 9:
                break
            gaps = frozenset(k for k, c in enumerate(s) if c == " ")
            n, c, p = best(j, gaps)
            opts.append((n + 1, c + len(prev & gaps), (j,) + p))
        return min(opts)

    return best(0, frozenset())


REPORTS = (
    page_wrap,
    page_chain,
    page_repeat,
    page_mirror,
    page_proof,
    page_rotors,
    page_slugs,
    page_fonts,
    page_rivers,
    page_islands,
    page_cuts,
    page_rows,
    page_plates,
    page_initials,
    page_window,
    page_codes,
    page_dictionary,
    page_bleed,
    page_probes,
    page_glue,
    page_strips,
    page_ladder,
    page_centers,
    page_ink,
    page_bundle,
    page_sorter,
    page_tiles,
    page_blocks,
    page_cycles,
    page_gutters,
)


def samples():
    for example in (
        "",
        "a",
        "abbba",
        "a a a a a a",
        "a b ab ba baba abab ababa",
        "aa aa aa aaa ab aaa",
        "a aa aaa aaaa aaaaa aaaaaa",
        "ab ba ab ba ab ba",
        "cat act tac bat cab tab cat",
        "ab cde fg a b c ab cb a",
        "a b c d e f g h i j",
        "abc bca cab abc abcabc",
        "a at cat cats cast coat oat oar",
        "abc ab abcdbca ba cab",
        "a b a c b a ab abc aba",
        "print press page proof paper ink book type",
        "ab bba acca aaba ab b",
        "c b a aa c ab bc a a c",
        "aaa aba aaa",
        "abcddcba abba",
        "ab cd ef gh ij kl mn op",
        "a ab b bc abc bc a a",
        "ink in i k inkin inks ink",
        "abc def ghi jkl mno pqr",
    ):
        yield example.split()
    rng = Random(73421)
    for n in range(20):
        alphabet = "abcdef"[: 2 + n % 5]
        yield [
            "".join(rng.choices(alphabet, k=rng.randint(1, 6)))
            for _ in range(5 + n % 6)
        ]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

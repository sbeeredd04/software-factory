"""Reference answers for type trays."""

from collections import Counter
from itertools import combinations, product
from random import Random


def trays():
    yield from [
        [],
        ["0"],
        ["5"],
        ["1"],
        ["303030"],
        ["0", "5", "1", "5", "0"],
        ["0000"] * 3,
        ["2222"] * 4,
        ["01234", "10125", "21034"],
        ["11111", "10001", "10501", "10001", "11111"],
        ["50505", "05050", "50505"],
        ["00100", "11111", "00100"],
        ["5555", "5005", "5555"],
        ["222", "222"],
        ["55055", "00000", "55055"],
        ["30031", "50105", "30031"],
        ["12345", "23450", "34501"],
        ["30303", "03030", "30303"],
        ["12000", "43005", "05500", "00010"],
        ["11111", "10101", "11111"],
        ["0400", "1213", "2551", "5052"],
    ]
    rng = Random(80721)
    for h, w in [(2, 8), (7, 3), (5, 5), (8, 8)]:
        for digits in ("00012345", "1122345"):
            yield ["".join(rng.choice(digits) for _ in range(w)) for _ in range(h)]


def answers(rows):
    h, w = len(rows), len(rows[0]) if rows else 0
    R, C = range(h), range(w)
    A = {(r, c): int(rows[r][c]) for r, c in product(R, C)}
    P = {p for p in A if A[p]}
    rim = {p for p in A if p[0] in (0, h - 1) or p[1] in (0, w - 1)}
    N = {
        p: {(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)} & A.keys()
        for p in A
        for r, c in [p]
    }

    def regions(points, flat=False):
        left = set(points)
        while left:
            group = {left.pop()}
            stack = list(group)
            while stack:
                p = stack.pop()
                for q in N[p] & left:
                    if not flat or A[p] == A[q]:
                        stack.append(q)
                        left.remove(q)
                        group.add(q)
            yield group

    def winners(scores, best=max):
        value = best(scores.values(), default=0)
        return value, tuple(sorted(p for p in scores if scores[p] == value))

    def strings(d):
        return tuple("".join(str(d[r, c]) for c in C) for r in R)

    def distance(p, q):
        return abs(p[0] - q[0]) + abs(p[1] - q[1])

    yield (
        "margins",
        (
            tuple(w - len(s.lstrip("0")) for s in rows),
            tuple(w - len(s.rstrip("0")) for s in rows),
            sum(len(s.strip("0")) for s in rows),
        ),
    )
    cuts = {c: sum(abs(A[r, c] - A[r, c + 1]) for r in R) for c in range(w - 1)}
    yield "seams", (tuple(cuts.values()), *winners(cuts, min))
    groups = list(regions(P))
    yield (
        "islands",
        (
            tuple(sorted(map(len, groups), reverse=True)),
            sum(bool(g & rim) for g in groups),
            sum(A[p] for g in groups if not g & rim for p in g),
        ),
    )
    holes = [g for g in regions(A.keys() - P) if not g & rim]
    yield (
        "pockets",
        (
            len(holes),
            sum(map(len, holes)),
            tuple(sorted(sum(len(N[p] & P) for p in g) for g in holes)),
        ),
    )
    size, starts = winners({min(g): len(g) for g in regions(P, True)})
    yield "plateau", (size, len(starts), min(starts, default=()))
    edge = sum((4 - len(N[p])) * A[p] for p in A)
    yield (
        "exposure",
        (
            edge + sum(max(0, A[p] - A[q]) for p in P for q in N[p]),
            edge,
            tuple(p for p in A if A[p] and all(A[q] < A[p] for q in N[p])),
        ),
    )
    delta = [abs(A[r, c] - A[h - 1 - r, w - 1 - c]) for r, c in A]
    yield (
        "proof",
        (tuple(s[::-1] for s in rows[::-1]), sum(map(bool, delta)), sum(delta)),
    )
    roll = "".join(s[::-1] if i % 2 else s for i, s in enumerate(rows)).replace("0", "")
    run = longest = changes = 0
    for i, v in enumerate(roll):
        same = i and v == roll[i - 1]
        changes += int(i > 0 and not same)
        run = run + 1 if same else 1
        longest = max(longest, run)
    yield "roller", (roll, changes, longest)
    cost, centers = winners({p: sum(A[q] * distance(p, q) for q in P) for p in P}, min)
    yield "center", (cost, min(centers, default=()), len(centers))
    out = dict.fromkeys(A, 0)
    moves = []
    for c in C:
        dest = h
        for r in reversed(R):
            if A[r, c]:
                dest -= 1
                out[dest, c] = A[r, c]
                moves.append(dest - r)
    yield "compact", (strings(out), sum(map(bool, moves)), sum(moves))
    wave = {p for p in P if A[p] == 5}
    unseen = P.copy()
    counts = []
    while wave:
        counts.append(len(wave))
        unseen -= wave
        wave = set.union(*(N[p] for p in wave)) & unseen
    yield "lift", (tuple(counts), sum(A[p] for p in unseen))

    def rises(p):
        yield 1
        for q in N[p]:
            if A[q] > A[p]:
                for length in rises(q):
                    yield 1 + length

    paths = {p: Counter(rises(p)) for p in P}
    size, starts = winners({p: max(paths[p]) for p in P})
    yield "rise", (size, sum(paths[p][size] for p in starts), starts)
    windows, rects = {}, {}
    for a, b in A:
        for i, j in product(range(a, h), range(b, w)):
            values = [A[p] for p in product(range(a, i + 1), range(b, j + 1))]
            if i - a == 1 and j - b == 2:
                windows[a, b] = values
            if all(values):
                rects[a, b, i, j] = len(values)
    yield (
        "window",
        (
            *winners({p: sum(v) for p, v in windows.items()}),
            sum(v.count(0) == 1 for v in windows.values()),
        ),
    )
    size, records = winners(rects)
    yield "chase", (size, len(records), min(records, default=()))
    diag = [[A[r, c] for r, c in A if r - c == d] for d in range(1 - w, h)]
    yield (
        "diagonal",
        (
            tuple(map(sum, diag)),
            sum(map(all, diag)),
            max((max(v) - min(v) for v in diag), default=0),
        ),
    )
    torque = {i: sum((i - r) * A[r, c] for r, c in A) for i in R}
    yield (
        "balance",
        (tuple(torque.values()), *winners({i: abs(torque[i]) for i in R}, min)),
    )
    gaps = [distance(p, q) for p, q in combinations(P, 2) if A[p] == A[q]]
    yield "spacing", (len(gaps), min(gaps, default=0), gaps.count(min(gaps, default=0)))
    swaps = [sum(x < y for x, y in combinations(s, 2)) for s in rows]
    yield (
        "sorter",
        (
            tuple("".join(sorted(s, reverse=True)) for s in rows),
            sum(swaps),
            tuple(i for i in R if not swaps[i]),
        ),
    )
    seen = tuple(
        (r, c) for r, c in A if A[r, c] > max((A[i, c] for i in range(r)), default=0)
    )
    yield (
        "silhouette",
        (
            seen,
            tuple(sum(j == c for i, j in seen) for c in C),
            sum(A[p] for p in P - set(seen)),
        ),
    )
    rr = tuple(r for r in R if not any(A[r, c] for c in C))
    cc = tuple(c for c in C if not any(A[r, c] for r in R))
    yield (
        "trim",
        (
            tuple(
                "".join(rows[r][c] for c in C if c not in cc) for r in R if r not in rr
            ),
            rr,
            cc,
        ),
    )
    ink = {p for p in A if A[p] % 2}
    yield (
        "print",
        (
            sum((r, c - 1) not in ink for r, c in ink),
            sum((r - 1, c) not in ink for r, c in ink),
            tuple(
                sorted(
                    (r, c)
                    for r, c in ink
                    if {(r, c - 1), (r, c + 1)} & ink and {(r - 1, c), (r + 1, c)} & ink
                )
            ),
        ),
    )
    out = {p: sorted(A[q] for q in N[p] | {p})[len(N[p]) // 2] for p in A}
    yield (
        "stamp",
        (strings(out), sum(out[p] > A[p] for p in A), sum(out[p] < A[p] for p in A)),
    )
    costs = {}
    for down in combinations(range(h + w - 2), h - 1) if h else ():
        r = c = 0
        score, moves = A[0, 0], ""
        for k in range(h + w - 2):
            r += k in down
            c += k not in down
            moves += "D" if k in down else "R"
            score += A[r, c]
        costs[moves] = score
    cost, best = winners(costs, min)
    yield "route", (cost, len(best), min(best, default=""))
    peak = max(A.values(), default=0)
    levels = tuple(sum(x >= i for x in A.values()) for i in range(1, peak + 1))
    yield (
        "overflow",
        (
            levels,
            sum(x % 2 for x in levels),
            tuple(p for p in A if peak and A[p] == peak),
        ),
    )
    cracks = {}
    for r in R:
        cols = [c for c in C if A[r, c]]
        for a, b in zip(cols, cols[1:]):
            if b - a > 1 and A[r, a] == A[r, b]:
                cracks[r, a + 1, b - a - 1] = A[r, a] * (b - a - 1)
    yield "cracks", (tuple(cracks), sum(cracks.values()))
    inc = {p: len(list(regions(P - {p}))) - len(groups) for p in P}
    yield "pins", (tuple(sorted(p for p in P if inc[p] > 0)), max([0, *inc.values()]))
    scores = {}
    for i, j in product(range(1, h), range(1, w)):
        sums = [0] * 4
        for r, c in A:
            sums[2 * (r >= i) + (c >= j)] += A[r, c]
        scores[i, j] = max(sums) - min(sums)
    cost, best = winners(scores, min)
    yield "quads", (cost, len(best), min(best, default=()))
    links = {p: sum(A[p] + A[q] == 5 for q in N[p]) for p in A}
    yield (
        "complements",
        (
            sum(links.values()) // 2,
            tuple(p for p in A if links[p] >= 2),
            sum(A[p] for p in A if not links[p]),
        ),
    )
    spiral, layers = "", []
    for k in range((min(w, h) + 1) // 2):
        i, j = h - 1 - k, w - 1 - k
        perimeter = [(k, c) for c in range(k, j + 1)] + [
            (r, j) for r in range(k + 1, i + 1)
        ]
        if i > k and j > k:
            perimeter += [(i, c) for c in range(j - 1, k - 1, -1)] + [
                (r, k) for r in range(i - 1, k, -1)
            ]
        layers.append(sum(A[p] for p in perimeter))
        spiral += "".join(str(A[p]) for p in perimeter)
    yield "spiral", (spiral, tuple(layers))
    ends = Counter()
    longest = 0
    for p in P:
        steps = 0
        while any(A[q] < A[p] for q in N[p]):
            p = min(N[p], key=lambda q: (A[q], q))
            steps += 1
        ends[p] += 1
        longest = max(longest, steps)
    yield "drain", (tuple(sorted(ends)), tuple(ends[p] for p in sorted(ends)), longest)


def cases():
    for tray in trays():
        for name, expected in answers(tray):
            yield "grid_" + name, tray.copy(), expected

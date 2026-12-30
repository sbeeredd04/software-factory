"""Reference answers for parcel locker layouts."""

from collections import Counter
from itertools import combinations, product, groupby
from random import Random


def layouts():
    yield from [
        [],
        ["."],
        ["X"],
        ["A"],
        ["..A.B.C."],
        ["X", "A", ".", "C", ".", "B"],
        ["...."] * 3,
        ["XXXX"] * 4,
        ["ABCAB", "BCABC", "CABCA"],
        ["XXXXX", "X...X", "X.B.X", "X...X", "XXXXX"],
        ["A.B.C", ".X.X.", "C.B.A"],
        ["XX.XX", ".....", "XX.XX"],
        ["ABAB", "C.C.", "ABAB"],
        ["...", "XXX", "..."],
        ["ABXBA", "C.X.C", "ABXBA"],
        ["A.B.C", "X.X.X", "C.B.A"],
        ["A..A.", "..A..", "A..A."],
        ["A.B.A", "..X..", "C.B.C"],
        [".X...", "AB..B", ".X..C", "...XA"],
        [".....", ".X.X.", "....."],
        ["B.C.", "A.BX", "XAA.", ".X.C"],
    ]
    rng = Random(73402)
    for h, w in [(2, 8), (7, 3), (5, 5), (8, 8)]:
        for alphabet in ("....XABC", ".XXABC"):
            yield ["".join(rng.choice(alphabet) for _ in range(w)) for _ in range(h)]


def answers(rows):
    h, w = len(rows), len(rows[0]) if rows else 0
    R, C = range(h), range(w)
    classes = "ABC"
    A = {(r, c): rows[r][c] for r, c in product(R, C)}
    L = {p for p in A if A[p] in classes}
    D = {p for p in A if A[p] == "."}
    X = A.keys() - L - D
    N = {
        (r, c): {(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)} & A.keys()
        for r, c in A
    }

    def weight(ch):
        return classes.find(ch) + 1

    def total(points):
        return sum(weight(A[p]) for p in points)

    def distance(p, q):
        return abs(p[0] - q[0]) + abs(p[1] - q[1])

    def regions(points, links=N):
        left = set(points)
        while left:
            component = {left.pop()}
            todo = list(component)
            while todo:
                more = links[todo.pop()] & left
                todo.extend(more)
                component.update(more)
                left -= more
            yield component

    def winners(scores, best=max):
        value = best(scores.values(), default=0)
        return value, tuple(sorted(p for p in scores if scores[p] == value))

    def render(mapping):
        return tuple("".join(mapping[r, c] for c in C) for r in R)

    faces = {p: len(N[p] & D) for p in L}
    yield (
        "frontage",
        (
            sum(faces.values()),
            tuple(sum(faces[p] for p in L if A[p] == k) for k in classes),
            tuple(sorted(p for p in L if not faces[p])),
        ),
    )
    rim = {p for p in A if len(N[p]) < 4}
    reached = set().union(*(g for g in regions(D) if g & rim))
    served = {p for p in L if N[p] & reached}
    yield "reception", (len(reached), tuple(sorted(served)), total(L - served))
    votes = Counter()
    for p in D:
        wave = {p}
        visited = set()
        while wave:
            adjacent = set.union(*(N[q] for q in wave))
            found = {A[q] for q in adjacent & L}
            if found:
                votes[min(found) if len(found) == 1 else "tie"] += 1
                break
            visited.update(wave)
            wave = adjacent & D - visited
        else:
            votes["lost"] += 1
    yield "couriers", (tuple(votes[k] for k in classes), votes["tie"], votes["lost"])
    routes = [
        (a, b, c)
        for b in L
        if A[b] == "B"
        for a in N[b]
        if A[a] == "A"
        for c in N[b]
        if A[c] == "C"
    ]
    yield (
        "bundles",
        (
            len(routes),
            tuple(sorted({b for a, b, c in routes})),
            len({(a, c) for a, b, c in routes}),
        ),
    )
    base = max(map(len, regions(D)), default=0)
    gains = {p: max(map(len, regions(D | {p}))) - base for p in X}
    yield "partitions", (*winners(gains), list(gains.values()).count(0))
    pairs = [(rows[r][c], rows[r][w - 1 - c]) for r, c in product(R, range(w // 2))]
    yield (
        "fold",
        (
            sum(a == b for a, b in pairs),
            sum(a != b and a in classes and b in classes for a, b in pairs),
            sum(weight(a) + weight(b) for a, b in pairs if "X" in (a, b)),
        ),
    )
    dispatched = []
    travel = 0
    for row in rows:
        parts = []
        for segment in row.split("X"):
            new = "".join(sorted(segment, key="ABC.".index))
            parts.append(new)
            for k in classes:
                oldpos = [i for i, ch in enumerate(segment) if ch == k]
                newpos = [i for i, ch in enumerate(new) if ch == k]
                travel += sum(abs(i - j) for i, j in zip(oldpos, newpos))
        dispatched.append("X".join(parts))
    yield (
        "dispatch",
        (tuple(dispatched), sum(A[r, c] != dispatched[r][c] for r, c in A), travel),
    )
    beams = {}
    for p, q in combinations(sorted(L), 2):
        r, c = p
        i, j = q
        if r == i or c == j:
            inside = (
                {(r, t) for t in range(c + 1, j)}
                if r == i
                else {(t, c) for t in range(r + 1, i)}
            )
            if inside and inside <= D:
                beams[p, q] = len(inside)
    horiz = sum(p[0] == q[0] for p, q in beams)
    yield "beams", (horiz, len(beams) - horiz, *winners(beams))
    squares = {}
    for r, c in D:
        for side in range(1, min(h - r, w - c) + 1):
            if set(product(range(r, r + side), range(c, c + side))) <= D:
                squares[r, c] = side
    yield "lobbies", (*winners(squares), sum(squares.values()))

    def length(r, c, i, j):
        n = 0
        while (r + i, c + j) in D:
            r, c = r + i, c + j
            n += 1
        return n

    runs = {
        (r, c): (
            1 + length(r, c, 0, 1) + length(r, c, 0, -1),
            1 + length(r, c, 1, 0) + length(r, c, -1, 0),
        )
        for r, c in D
    }
    yield (
        "aisles",
        (
            *winners({p: x * y for p, (x, y) in runs.items()}),
            sum(min(pair) > 1 for pair in runs.values()),
        ),
    )
    top = [[(r, c) for r in R] for c in C]
    left = [[(r, c) for c in C] for r in R]
    seen = Counter()
    counts = []
    for lines in [
        top,
        [line[::-1] for line in left],
        [line[::-1] for line in top],
        left,
    ]:
        first = {next((p for p in line if p not in D), None) for line in lines} & L
        counts.append(len(first))
        seen.update(first)
    yield (
        "street",
        (
            tuple(counts),
            tuple(sorted(p for p in seen if seen[p] > 1)),
            total(L - seen.keys()),
        ),
    )
    yield (
        "rows",
        (
            *winners(
                {
                    (i, j): sum(a != b for a, b in zip(rows[i], rows[j]))
                    for i, j in combinations(R, 2)
                },
                min,
            ),
            len(set(rows)),
        ),
    )
    shifts = {k: total((r, c) for r, c in L if (r, (c + k) % w) in X) for k in C}
    yield "shift", (tuple(shifts.values()), *winners(shifts))
    cover = Counter()
    areas = []
    for k in classes:
        cells = [p for p in L if A[p] == k]
        area = set()
        if cells:
            rs, cs = zip(*cells)
            area = set(
                product(range(min(rs), max(rs) + 1), range(min(cs), max(cs) + 1))
            )
            cover.update(area)
        areas.append(len(area))
    yield (
        "boxes",
        (
            tuple(areas),
            tuple(sorted(p for p in cover if cover[p] > 1)),
            len(X & cover.keys()),
        ),
    )
    cuts = {
        i: sum(
            abs(sum(1 if r <= i else -1 for r, c in L if A[r, c] == k)) for k in classes
        )
        for i in range(h - 1)
    }
    val, opt = winners(cuts, min)
    yield (
        "divider",
        (val, opt, tuple(sum((i, c) in D and (i + 1, c) in D for c in C) for i in opt)),
    )
    number, ways = 0, 1
    for row in rows:
        for k, g in groupby(row):
            if k == ".":
                n = len(list(g))
                number += n // 2
                if n % 2:
                    ways *= n // 2 + 1
    yield "packing", (number, ways, len(D) - 2 * number)
    centers = []
    for r in R:
        cols = [c for c in C if (r, c) in L]
        for a, b, c in zip(cols, cols[1:], cols[2:]):
            if rows[r][a] + rows[r][b] + rows[r][c] in ("ABC", "BCA", "CAB"):
                centers.append((r, b))
    yield (
        "cycles",
        (
            tuple(sum(i == r for i, j in centers) for r in R),
            len(centers),
            tuple(centers),
        ),
    )
    links = {p: set() for p in L}
    for p, q in combinations(L, 2):
        if A[p] == A[q] and sorted(abs(a - b) for a, b in zip(p, q)) == [1, 2]:
            links[p].add(q)
            links[q].add(p)
    sizes = list(map(len, regions(L, links)))
    yield (
        "relay",
        (sum(map(len, links.values())) // 2, len(sizes), max(sizes, default=0)),
    )
    radius, opt = winners(
        {p: max((distance(p, q) for q in L), default=0) for p in D}, min
    )
    yield (
        "reserve",
        (radius, opt, min((sum(distance(p, q) for q in L) for p in opt), default=0)),
    )
    new = A.copy()
    ties = []
    for p in sorted(D):
        freq = Counter(A[q] for q in N[p] & L)
        _, best = winners(freq)
        if len(best) > 1:
            ties.append(p)
        elif best:
            new[p] = best[0]
    yield (
        "signage",
        (render(new), tuple(sum(new[p] == k for p in D) for k in classes), tuple(ties)),
    )
    turned = tuple("".join(col) for col in zip(*rows[::-1]))
    yield (
        "rotation",
        (
            turned,
            tuple(sum(map(weight, row)) for row in turned),
            tuple(i for i in C if turned[i] == turned[i][::-1]),
        ),
    )
    tokens = tuple(
        (k, len(list(g)))
        for k, g in groupby(A[p] for line in top for p in line if p not in D)
    )
    yield "tokens", (tokens, max((n for k, n in tokens if k in classes), default=0))
    records = tuple(
        sorted(
            (min(g), len(g & D), total(g))
            for g in regions(D | L)
            if set(classes) <= {A[p] for p in g}
        )
    )
    yield "bays", (records, total(L) - sum(v for p, n, v in records))
    blocks = {}
    cover.clear()
    for r, c in product(range(h - 1), range(w - 1)):
        cells = set(product((r, r + 1), (c, c + 1)))
        if {A[p] for p in cells} == set("ABC."):
            blocks[r, c] = cells
            cover.update(cells)
    yield "paving", (tuple(blocks), len(cover), max(cover.values(), default=0))
    lines = tuple(
        "".join(A[r, c] for r, c in sorted(L) if r + c == i) for i in range(h + w - 1)
    )
    yield (
        "loading",
        (
            lines,
            sum(len(set(s)) == 3 for s in lines),
            max((sum(map(weight, s)) for s in lines), default=0),
        ),
    )
    paths = {(): 0} if h else {}
    for r in R:
        paths = {
            path + (c,): v + weight(A[r, c])
            for path, v in paths.items()
            for c in C
            if (r, c) not in X and (not path or abs(path[-1] - c) <= 1)
        }
    value, opt = winners(paths)
    yield "sweep", (value, len(opt), min(opt, default=()))
    remaining = D.copy()
    rounds = []
    while gone := {p for p in remaining if len(N[p] & remaining) <= 1}:
        rounds.append(len(gone))
        remaining -= gone
    yield (
        "exits",
        (tuple(rounds), render(A | dict.fromkeys(D - remaining, "X")), len(remaining)),
    )
    freq = Counter()
    labels = {}
    for p in sorted(L):
        freq[A[p]] += 1
        labels[p] = A[p] + str(freq[A[p]])
    order = [p for line in top for p in reversed(line) if p in L]
    yield (
        "labels",
        (tuple(labels[p] for p in order), sum(p != q for p, q in zip(labels, order))),
    )
    val, opt = winners(
        {
            (p, q): distance(p, q) * abs(weight(A[p]) - weight(A[q]))
            for p, q in combinations(sorted(L), 2)
            if A[p] != A[q]
        },
        min,
    )
    yield "offsets", (val, len(opt), min(opt, default=()))
    border = [(0, c) for c in C] + [(r, w - 1) for r in range(1, h)]
    if w > 1 and h > 1:
        border += [(h - 1, c) for c in range(w - 2, -1, -1)] + [
            (r, 0) for r in range(h - 2, 0, -1)
        ]
    line = "".join(A[p] for p in border if p in L)
    transitions = list(zip(line, line[1:] + line[:1]))
    yield (
        "perimeter",
        (
            line,
            sum(abs(weight(a) - weight(b)) for a, b in transitions),
            len(set(transitions)),
        ),
    )


def cases():
    for layout in layouts():
        for name, expected in answers(layout):
            yield "grid_" + name, layout.copy(), expected

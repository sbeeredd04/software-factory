"""Deterministic reference cases for the orchard field reports."""

from collections import defaultdict
from copy import deepcopy
from itertools import combinations, groupby, pairwise
from random import Random


def _runs(values):
    for _, group in groupby(enumerate(values), lambda iv: iv[1] - iv[0]):
        yield [v for _, v in group]


def _median(numbers):
    return sorted(numbers)[(len(numbers) - 1) // 2]


def _soil(data):
    keys = "revisions corrections latest medians swings decline droughts soaks recovery peaks gaps dose exposure flips alerts window trends stable snapshot spread outliers consensus cleanest contention balance fleet".split()
    out = {k: [] for k in keys}
    raw = defaultdict(list)
    probes = defaultdict(list)
    days = defaultdict(list)
    for p, d, m, s in data:
        raw[p, d].append((m, s))
    for (p, d), values in sorted(raw.items()):
        m, s = values[-1]
        probes[p].append((d, m, s))
        days[d].append((p, m, s))
        if len(values) > 1:
            out["revisions"].append((p, d, len(values)))
        if values[0] != values[-1]:
            out["corrections"].append((p, d, m - values[0][0], s - values[0][1]))
    for p, seq in probes.items():
        last, level, salt = seq[-1]
        if level < 30:
            out["latest"].append((p, last, level))
        if max(days) - last <= 2:
            out["snapshot"].append((p, level, salt))
        clean = [m for d, m, s in seq if s < 5]
        if clean:
            out["medians"].append((p, _median(clean)))
        dose = sum(max(40 - m, 0) for m in clean)
        if dose:
            out["dose"].append((p, dose))
        exposure = 0
        for (a, x, s), (b, y, _) in pairwise(seq):
            if abs(y - x) >= 20:
                out["swings"].append((p, b, y - x))
            if b > a + 1:
                out["gaps"].append((p, a + 1, b - 1))
            if s >= 5:
                exposure += b - a
        out["exposure"].append((p, exposure))
        for (a, x, _), (b, y, _) in combinations(seq, 2):
            if x > y:
                out["decline"].append((p, a, b, x - y))
        dry = [d for d, m, s in seq if m < 30]
        wet = [d for d, m, s in seq if m >= 70]
        for run in _runs(dry):
            if len(run) >= 2:
                out["droughts"].append((p, run[0], len(run)))
        for run in _runs(wet):
            out["soaks"].append((p, run[0], len(run)))
        for run in _runs([d for d, m, s in seq if m < 30 and s >= 5]):
            out["alerts"].append((p, run[0]))
        for d in dry:
            later = [w for w in wet if w > d]
            if later:
                out["recovery"].append((p, d, later[0]))
        extreme = [(d, m < 30) for d, m, s in seq if m < 30 or m >= 70]
        for (_, first), (d, second) in pairwise(extreme):
            if first != second:
                out["flips"].append((p, d))
        for (a, x, s), (b, y, t), (c, z, u) in zip(seq, seq[1:], seq[2:]):
            if x < y > z:
                out["peaks"].append((p, b))
            if c == a + 2:
                out["window"].append((p, a, s + t + u))
            if x < y < z and s > t > u:
                out["trends"].append((p, a, c))
        for i, (d, _, _) in enumerate(seq):
            for j in range(i + 1, len(seq) + 1):
                nums = [m for _, m, _ in seq[i:j]]
                if max(nums) - min(nums) <= 5:
                    out["stable"].append((p, d, j - i))
    for k in ("decline", "soaks", "window", "stable"):
        out[k] = min(out[k], key=lambda r: (-r[-1], r), default=None)
    best = None
    for d, readings in sorted(days.items()):
        nums = [m for p, m, s in readings]
        n = len(nums)
        if n > 1:
            out["spread"].append((d, max(nums) - min(nums)))
            if sum(m < 30 for m in nums) * 2 > n:
                out["consensus"].append(d)
            if best is None or sum(nums) * len(days[best[0]]) > best[1] * n:
                best = (d, sum(nums))
        winner = min(readings, key=lambda r: (r[2], -r[1], r[0]))
        out["cleanest"].append((d, winner[0]))
        for p, m, s in readings:
            if abs(m - _median(nums)) >= 20:
                out["outliers"].append((d, p))
            if m < 30:
                out["contention"].extend((d, p, q) for q, v, _ in readings if v >= 70)
        if n == len(probes) and max(s for p, m, s in readings) < 5:
            out["fleet"].append(d)
    out["balance"] = best
    return out


def _grove(grid):
    h = len(grid)
    w = len(grid[0]) if grid else 0
    age = {(i, j): v for i, row in enumerate(grid) for j, v in enumerate(row)}
    trees = {p for p in age if age[p]}
    empty = set(age) - trees
    young = {p for p in trees if age[p] <= 3}
    old = {p for p in trees if age[p] >= 8}
    out = {}

    def neighbors(p):
        i, j = p
        return {(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)} & age.keys()

    def depth(p):
        i, j = p
        return min(i, j, h - 1 - i, w - 1 - j)

    def largest(items):
        return min(items, key=lambda t: (-t[-1], t), default=None)

    def perimeter(patch):
        return sum(4 - len(neighbors(p) & patch) for p in patch)

    def patches(group):
        left = group.copy()
        while left:
            seen = {left.pop()}
            todo = list(seen)
            while todo:
                new = neighbors(todo.pop()) & left
                todo.extend(new)
                seen.update(new)
                left -= new
            yield seen

    out["isolated"] = [p for p in trees if not neighbors(p) & trees]
    out["nursery"] = [p for p in empty if len(neighbors(p) & old) >= 2 and not neighbors(p) & young]
    out["canopy"] = [
        p for p in trees if neighbors(p) & trees and max(age[q] for q in neighbors(p)) < age[p]
    ]
    out["shade"] = [(i, j) for i, j in young if any(grid[k][j] > grid[i][j] for k in range(i))]
    out["screen"] = [
        (i, j)
        for i, j in trees
        if grid[i][j] > min(max(grid[i][:j], default=0), max(grid[i][j + 1 :], default=0))
    ]
    out["contacts"] = [
        (i, j, len(neighbors((i, j)) & young)) for i, j in old if neighbors((i, j)) & young
    ]
    out["contrast"] = largest(
        (p, q, abs(age[p] - age[q])) for p in trees for q in neighbors(p) & trees if p < q
    )
    out["perimeter"] = perimeter(trees)
    out["shelter"] = [p for p in trees if len(neighbors(p) & trees) == 4]
    out["depth"] = largest((*p, depth(p)) for p in trees)
    out["replant"] = min(
        ((i, j, abs(i - k) + abs(j - col_idx)) for i, j in empty for k, col_idx in old),
        key=lambda t: (t[-1], t),
        default=None,
    )
    out["pairs"] = [
        ((i, j), (k, col_idx))
        for i, j in young
        for k, col_idx in old
        if abs(i - k) == abs(j - col_idx) == 1 and not grid[i][col_idx] and not grid[k][j]
    ]
    out["blocks"] = []
    squares = []
    for i, j in trees:
        for size in range(1, min(h - i, w - j) + 1):
            values = [grid[r][c] for r in range(i, i + size) for c in range(j, j + size)]
            if 0 in values:
                break
            if size == 2:
                out["blocks"].append((i, j, sum(values)))
            squares.append((i, j, size))
    out["square"] = largest(squares)
    out["corridors"] = []
    out["rows"] = []
    out["symmetry"] = []
    harvest = []
    for i, row in enumerate(grid):
        for run in _runs([j for j, v in enumerate(row) if not v]):
            if run[0] and run[-1] < w - 1 and len(run) > 1:
                out["corridors"].append((i, run[0], len(run)))
        count = sum(v > 0 for v in row)
        if count:
            out["rows"].append((i, count, sum(row)))
        if max(row) >= 8 and not any(0 < v <= 3 for v in row):
            harvest.append((i, sum(v for v in row if v >= 8)))
        mismatch = sum(x != y for x, y in zip(row, reversed(row))) // 2
        if mismatch:
            out["symmetry"].append((i, mismatch))
    out["harvest"] = largest(harvest)
    out["rows"].sort(key=lambda t: (-t[1], -t[2], t[0]))
    out["avenue"] = largest(
        (run[0], j, len(run))
        for j in range(w)
        for run in _runs([i for i in range(h) if grid[i][j]])
    )
    out["vintage"] = [
        (j, max(set(col) - {0}, key=lambda a: (col.count(a), a)))
        for j, col in enumerate(zip(*grid))
        if any(col)
    ]
    groups = list(patches(trees))
    out["clusters"] = [(min(g), len(g), sum(age[p] for p in g)) for g in groups]
    out["orchard"] = largest((min(g), len(g)) for g in patches(old))
    out["pockets"] = [(min(g), len(g)) for g in patches(empty) if all(depth(p) for p in g)]
    out["bridges"] = [p for p in empty if sum(bool(neighbors(p) & g) for g in groups) >= 2]
    out["crowding"] = [(min(g), len(g & young)) for g in groups if len(g & young) * 2 > len(g)]
    out["fence"] = largest((min(g), perimeter(g)) for g in groups)
    return out


def _watering(data):
    out = {}
    zones = sorted(data)
    hours = range(24)
    counts = {z: [sum(a <= h < b for a, b, r in data[z]) for h in hours] for z in zones}
    flow = {z: [sum(r for a, b, r in data[z] if a <= h < b) for h in hours] for z in zones}
    active = {z: [h for h in hours if flow[z][h]] for z in zones}
    live = [[z for z in zones if flow[z][h]] for h in hours]
    total = [sum(flow[z][h] for z in zones) for h in hours]
    running = [z for z in zones if active[z]]
    out["totals"] = [(z, len(active[z]), sum(flow[z])) for z in zones]
    out["sessions"] = [(z, g[0], g[-1] + 1) for z in zones for g in _runs(active[z])]
    out["rest"] = [(z, a + 1, b) for z in zones for a, b in pairwise(active[z]) if b - a >= 3]
    out["double"] = [(z, h, n) for z in zones for h, n in enumerate(counts[z]) if n > 1]
    out["repeats"] = [
        (z, *event, data[z].count(event))
        for z in zones
        for event in set(data[z])
        if data[z].count(event) > 1
    ]
    starters = defaultdict(set)
    for z in zones:
        for a, b, r in data[z]:
            starters[a].add(z)
    out["starts"] = [(h, len(group)) for h, group in starters.items() if len(group) > 1]
    out["finishes"] = [(z, active[z][-1] + 1, flow[z][active[z][-1]]) for z in running]
    out["pulse"] = min(
        ((z, h, flow[z][h]) for z in running for h in active[z]),
        key=lambda t: (-t[2], t),
        default=None,
    )
    diffs = [v - u for u, v in pairwise([0] + total)]
    out["ramp"] = (diffs.index(max(diffs)), max(diffs)) if max(diffs) > 0 else None
    out["peak"] = [(h, v) for h, v in enumerate(total) if v and v == max(total)]
    out["pressure"] = [
        (g[0], g[-1] + 1, sum(total[h] - 10 for h in g))
        for g in _runs([h for h in hours if total[h] > 10])
    ]
    out["capacity"] = sum(min(10, t) for t in total)
    lost = defaultdict(int)
    for h in hours:
        left = 10
        for z in zones:
            lost[z] += max(flow[z][h] - left, 0)
            left = max(0, left - flow[z][h])
    out["priority"] = [(z, n) for z, n in lost.items() if n]
    quiet = list(_runs([h for h in hours if not live[h]]))
    out["quiet"] = min(
        ((g[0], g[-1] + 1) for g in quiet), key=lambda t: (t[0] - t[1], t), default=None
    )
    out["overlap"] = [
        (a, b, len(set(active[a]) & set(active[b])))
        for a, b in combinations(running, 2)
        if set(active[a]) & set(active[b])
    ]
    solo = {z: [h for h in hours if live[h] == [z]] for z in zones}
    out["exclusive"] = [(z, len(solo[z])) for z in zones if solo[z]]
    out["handoff"] = [
        (h, a[0], b[0])
        for h, (a, b) in enumerate(pairwise(live), 1)
        if a != b and len(a) == len(b) == 1
    ]
    out["cycles"] = [
        (g[0], g[-1] + 1, sum(total[h] for h in g)) for g in _runs([h for h in hours if live[h]])
    ]
    out["shifts"] = [(h, live[h]) for h in hours if live[h] != (live[h - 1] if h else [])]
    out["fraction"] = [
        (z, next(h for h in hours if 2 * sum(flow[z][: h + 1]) >= sum(flow[z]))) for z in running
    ]
    out["night"] = []
    for z in zones:
        n = sum(flow[z][:6]) + sum(flow[z][20:])
        if 2 * n > sum(flow[z]):
            out["night"].append((z, n))
    out["budget"] = next(
        ((h, 50 - sum(total[:h])) for h in hours if sum(total[: h + 1]) >= 50), None
    )
    windows = [sum(total[h : h + 3]) for h in range(22)]
    out["window"] = (windows.index(max(windows)), max(windows)) if running else None
    out["solo"] = min(
        ((z, g[0], len(g)) for z in zones for g in _runs(solo[z])),
        key=lambda t: (-t[2], t),
        default=None,
    )
    out["order"] = sorted(running, key=lambda z: (active[z][0], -sum(flow[z]), z))
    out["dispatch"] = []
    end = 0
    for b, a, z, r in sorted((b, a, z, r) for z in zones for a, b, r in data[z]):
        if a >= end:
            out["dispatch"].append((z, a, b, r))
            end = b
    return out


def _soil_inputs():
    yield []
    yield [("oak", 0, 30, 5)]
    yield [
        ("red", 2, 100, 0),
        ("red", 0, 20, 9),
        ("red", 3, 70, 4),
        ("red", 1, 25, 8),
        ("red", 2, 30, 5),
        ("red", 0, 20, 9),
        ("red", 4, 72, 4),
        ("red", 9, 69, 3),
        ("red", 10, 67, 2),
        ("red", 13, 15, 1),
        ("red", 14, 19, 0),
        ("red", 15, 70, 0),
    ]
    yield [
        (p, day, v, s)
        for p in ("north", "east")
        for day, (v, s) in enumerate([(70, 5), (69, 4), (20, 0), (0, 0), (70, 5), (90, 0)])
    ]
    yield [
        ("b", 8, 40, 0),
        ("c", 8, 20, 0),
        ("a", 8, 0, 0),
        ("a", 1, 71, 4),
        ("c", 1, 29, 9),
        ("c", 4, 5, 2),
        ("b", 1, 71, 4),
        ("b", 5, 38, 5),
        ("a", 3, 81, 1),
        ("a", 1, 26, 0),
        ("a", 1, 71, 4),
        ("a", 6, 80, 1),
    ]
    for i in range(3):
        yield [
            ("hill", i, 12, 8),
            ("hill", i + 2, 29, 5),
            ("hill", i + 4, 70, 2),
            ("hill", i + 5, 71, 1),
            ("hill", i + 8, 20, 0),
            ("bank", i + 2, 50, 3),
            ("bank", i + 4, 69, 3),
            ("bank", i + 5, 5, 1),
        ]
    rng = Random(417)
    for i in range(8):
        rows = []
        for p in ("bed", "ridge", "bank", "row")[: 2 + i % 3]:
            for day in range(1, 10 + i % 4):
                if rng.randrange(5):
                    rows.append(
                        (
                            p,
                            day,
                            rng.choice([10, 25, 29, 30, 40, 60, 69, 70, 90]),
                            rng.randrange(10),
                        )
                    )
                    if not rng.randrange(4):
                        rows.append((p, day, rng.randrange(101), rng.randrange(10)))
        rng.shuffle(rows)
        yield rows


def _grove_inputs():
    yield []
    yield [[0]]
    yield [[8]]
    yield [[4, 0, 0, 8, 0, 0, 9, 8, 3, 0, 3]]
    yield [[3], [7], [8], [0], [1], [1], [1]]
    yield [[1, 0, 0, 2], [0, 9, 8, 0], [0, 0, 0, 9], [1, 0, 0, 3]]
    yield [[8, 9, 8, 9, 8], [9, 0, 8, 0, 9], [8, 8, 8, 8, 8], [1, 2, 3, 9, 1]]
    yield [[1, 1, 1, 1], [1, 3, 1, 1], [1, 2, 2, 1], [1, 1, 1, 1]]
    yield [[0, 0, 0], [0, 0, 0]]
    yield [[8, 0, 8], [0, 0, 0], [8, 0, 8]]
    yield [[0, 0, 0, 8], [0, 2, 0, 8], [1, 2, 1, 0], [0, 2, 0, 9]]
    yield [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 9, 0, 0],
        [1, 0, 0, 9, 9, 9, 0],
        [0, 8, 0, 0, 9, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
    ]
    yield [[9, 0, 1, 0, 0], [9, 9, 9, 0, 2], [9, 9, 9, 0, 0], [0, 0, 0, 8, 0]]
    rng = Random(503)
    for i in range(8):
        values = [0] * (i + 2) + [1, 1, 2, 3, 4, 6, 8, 8, 10]
        yield [[rng.choice(values) for _ in range(5 + i % 4)] for _ in range(4 + i % 3)]


def _watering_inputs():
    yield {}
    yield {"drip": []}
    yield {"top": [(0, 24, 10)], "lower": [(0, 24, 1)]}
    yield {
        "b": [(18, 22, 5), (0, 2, 2), (2, 5, 8)],
        "c": [(5, 8, 6), (8, 10, 3)],
        "a": [(10, 12, 1), (20, 24, 4)],
    }
    yield {
        "e": [(0, 4, 5), (0, 4, 5)],
        "d": [(0, 4, 5), (0, 4, 4), (4, 5, 1)],
        "f": [(5, 8, 8), (15, 17, 1)],
    }
    yield {"south": [(20, 24, 3), (2, 6, 3)], "east": [(2, 6, 3), (20, 24, 3)], "west": []}
    yield {"late": [(23, 24, 1)], "early": [(0, 1, 1)], "mid": [(11, 13, 2)]}
    yield {"peak": [(12, 17, 10)], "next": [(17, 19, 1)]}
    yield {"spray": [(5, 6, 2), (19, 20, 2)], "drip": [(6, 7, 7), (20, 21, 7)]}
    rng = Random(909)
    for i in range(7):
        plan = {}
        for z in ("pear", "lime", "fig", "plum")[: 2 + i % 3]:
            events = []
            for _ in range(3 + i % 4):
                a = rng.randrange(24)
                events.append((a, min(24, a + rng.randrange(1, 7)), rng.randrange(1, 11)))
            if rng.randrange(2):
                events.append(events[1])
            plan[z] = events
        yield plan


def cases():
    for prefix, inputs, reports in [
        ("soil", _soil_inputs, _soil),
        ("grove", _grove_inputs, _grove),
        ("watering", _watering_inputs, _watering),
    ]:
        for arg in inputs():
            for suffix, expected in reports(arg).items():
                if isinstance(expected, list) and suffix not in {"rows", "order", "dispatch"}:
                    expected.sort()
                yield f"{prefix}_{suffix}", deepcopy(arg), expected

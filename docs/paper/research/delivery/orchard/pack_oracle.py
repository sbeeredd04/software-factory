"""Independent expected results for the orchard workload."""

from copy import deepcopy
from itertools import combinations, groupby
from random import Random


def _groups(values, key):
    return [(k, list(g)) for k, g in groupby(sorted(values, key=key), key)]


def _runs(values, key):
    return [list(g) for _, g in groupby(values, key)]


def _grades(fruit):
    names, weights, sugar, marks = ([f[k] for f in fruit] for k in range(4))
    n = len(fruit)
    indices = range(n)
    faults = [
        [
            tag
            for tag, yes in [("marks", b >= 4), ("sugar", s < 8), ("weight", w < 90)]
            if yes
        ]
        for _, w, s, b in fruit
    ]
    rank = [
        0 if faults[i] else 1 + int(w >= 150 and s >= 12 and b <= 1)
        for i, (_, w, s, b) in enumerate(fruit)
    ]
    groups = _groups(indices, names.__getitem__)
    sound = [i for i in indices if rank[i]]
    bad = [i for i in indices if not rank[i]]

    def mass(xs):
        return sum(weights[i] for i in xs)

    out = {
        name: []
        for name in (
            "counts showcase typical swings boxes bands trim yield leaders downgrades samples clearance watch"
        ).split()
    }
    payout = ladder = 0
    fractions = []
    spreads = []
    for v, all_i in groups:
        good = [i for i in all_i if rank[i]]
        top = [i for i in good if rank[i] == 2]
        a, b, c = len(top), len(good) - len(top), len(all_i) - len(good)
        out["counts"].append((v, a, b, c))
        payout += max(0, (3 * mass(good) + 2 * mass(top)) // 100 - c)
        if good:
            out["showcase"].append(
                (v, min(good, key=lambda i: (-sugar[i], marks[i], -weights[i])))
            )
            out["typical"].append(
                (
                    v,
                    min(
                        good,
                        key=lambda i: (
                            abs(weights[i] * len(good) - mass(good)),
                            -sugar[i],
                        ),
                    ),
                )
            )
            out["samples"].extend(sorted(set(good[::4] + good[-1:])))
        for i, j in zip(good, good[1:]):
            diff = sugar[j] - sugar[i]
            if abs(diff) >= 3:
                out["swings"].append((i, j, diff))
        trios = min(a, len(good) // 3)
        out["boxes"].append((v, trios, len(good) - 3 * trios))
        bands = sorted(set(weights[i] // 50 for i in good))
        for run in _runs(list(enumerate(bands)), lambda z: z[1] - z[0]):
            out["bands"].append((v, run[0][1] * 50, run[-1][1] * 50 + 49))
        readings = sorted(sugar[i] for i in all_i)
        if len(readings) >= 4:
            readings = readings[1:-1]
        out["trim"].append((v, sum(readings) // len(readings)))
        fractions.append((v, mass(good), mass(all_i)))
        lengths = {}
        for p, i in enumerate(good):
            prior = good[:p]
            if all(sugar[i] > sugar[j] and weights[i] > weights[j] for j in prior):
                out["leaders"].append(i)
            lengths[i] = 1 + max(
                (lengths[j] for j in prior if sugar[j] < sugar[i]), default=0
            )
            ladder = max(ladder, lengths[i])
        out["downgrades"].append(
            (v, sum(rank[i] > rank[j] for i, j in zip(all_i, all_i[1:])))
        )
        for i in good:
            if mass(j for j in good if j <= i) >= 500 and sum(j <= i for j in top) >= 2:
                out["clearance"].append((v, i))
                break
        if len(good) >= 2:
            spreads.append(
                (
                    *[
                        max(row[i] for i in good) - min(row[i] for i in good)
                        for row in (sugar, weights)
                    ],
                    -len(good),
                    v,
                )
            )
        held = False
        for p, i in enumerate(all_i):
            if not held and p and not rank[i] and not rank[all_i[p - 1]]:
                held = True
                out["watch"].append((i, "hold"))
            elif held and rank[i] == 2:
                held = False
                out["watch"].append((i, "clear"))
    out["watch"].sort()
    out["samples"].sort()
    out["leaders"].sort()
    out["swings"].sort(key=lambda z: z[1])

    def position(f):
        v, g, t = f
        return sum((a * t, b, v) > (g * b, t, w) for w, a, b in fractions)

    out["yield"] = [(v, g * 100 // t) for v, g, t in sorted(fractions, key=position)]
    out["consistency"] = min(spreads)[-1] if spreads else None
    out["payout"] = payout
    out["ladder"] = ladder
    out["faults"] = [(i, faults[i][0]) for i in bad]
    runs = _runs(indices, lambda i: (names[i], bool(rank[i])))
    longest = max(
        (r for r in runs if rank[r[0]]), key=lambda r: (len(r), mass(r)), default=[]
    )
    out["streak"] = (longest[0], len(longest)) if longest else None
    out["recovery"] = []
    for i in bad:
        j = next(
            (j for j in sound if j > i and names[j] == names[i] and rank[j] == 2), None
        )
        if j is not None:
            out["recovery"].append((i, j))
    out["alerts"] = [
        i
        for i in range(2, n)
        if rank[i - 2 : i + 1].count(0) >= 2 or sum(marks[i - 2 : i + 1]) >= 7
    ]
    pending = []
    out["pairs"] = []
    for j in sound:
        for i in pending:
            if names[i] == names[j] and abs(weights[i] - weights[j]) <= 15:
                pending.remove(i)
                out["pairs"].append((i, j))
                break
        else:
            pending.append(j)
    out["review"] = sorted(bad, key=lambda i: (-len(faults[i]), -marks[i], weights[i]))[
        :3
    ]
    out["rescue"] = sorted(
        [
            (i, 150 - weights[i])
            for i in sound
            if 130 <= weights[i] < 150 and sugar[i] >= 12 and marks[i] <= 1
        ],
        key=lambda row: row[1],
    )
    out["blend"] = min(
        ((i, j) for i, j in combinations(sound, 2) if names[i] != names[j]),
        key=lambda z: (abs(mass(z) - 300), -sum(sugar[i] for i in z)),
        default=None,
    )
    out["batches"] = [
        (r[0], r[-1], ["reject", "standard", "select"][rank[r[0]]])
        for r in _runs(indices, rank.__getitem__)
        if len(r) > 1
    ]
    out["balance"] = min(
        range(1, n),
        key=lambda k: (
            abs(2 * mass(i for i in sound if i < k) - mass(sound)),
            abs(2 * k - n),
        ),
        default=None,
    )
    return out


def _packing(data):
    cap, lots = data["capacity"], data["lots"]
    n = len(lots)
    indices = range(n)
    crop, units, kg, due = ([lot[k] for lot in lots] for k in range(4))
    mass = [a * b for a, b in zip(units, kg)]
    fits = [cap // w for w in kg]
    duration = [(u + f - 1) // f for u, f in zip(units, fits)]
    last = [mass[i] - (duration[i] - 1) * kg[i] * fits[i] for i in indices]
    partial = [i for i in indices if units[i] % fits[i]]
    order = sorted(indices, key=due.__getitem__)
    out = {}
    out["manifest"] = [(i, duration[i], last[i]) for i in indices]
    out["slack"] = []
    out["reserve"] = []
    out["rotation"] = []
    queues = []
    for c, ids in _groups(indices, crop.__getitem__):
        count = sum(duration[i] for i in ids)
        rem = [i for i in ids if i in partial]
        out["slack"].append((c, count * cap - sum(mass[i] for i in ids), len(rem)))
        out["reserve"].append((c, (count + 9) // 10 + len({due[i] for i in rem})))
        out["rotation"].append(
            (c, sum(due[i] > due[j] for i, j in combinations(ids, 2)))
        )
        queues.append(sorted(ids, key=due.__getitem__))
    out["queues"] = [q[k] for k in indices for q in queues if k < len(q)]
    out["tight"] = min(
        indices,
        key=lambda i: (
            sum(mass[j] * duration[i] > mass[i] * duration[j] for j in indices),
            due[i],
        ),
        default=None,
    )
    out["priority"] = sorted(
        indices, key=lambda i: (due[i] - duration[i], -mass[i], due[i])
    )
    out["clock"], out["late"], out["rush"], out["dock"] = [], [], [], []
    clock = elapsed = rush = 0
    prev = None
    kept = []
    docks = [0, 0]
    for i in order:
        clock += int(prev is not None and crop[i] != prev)
        out["clock"].append((i, clock, clock + duration[i]))
        clock += duration[i]
        prev = crop[i]
        elapsed += duration[i]
        if elapsed > due[i]:
            out["late"].append((i, elapsed - due[i]))
        if rush + duration[i] <= due[i]:
            rush += duration[i]
            out["rush"].append(i)
        kept.append(duration[i])
        if sum(kept) > due[i]:
            kept.remove(max(kept))
        dock = docks.index(min(docks))
        docks[dock] += duration[i]
        out["dock"].append((i, dock + 1, docks[dock]))
    out["late"].sort(key=lambda z: (-z[1], due[z[0]]))
    out["overtime"] = max((t for _, t in out["late"]), default=0)
    out["slots"] = len(kept)
    delay = [max(0, sum(duration[: i + 1]) - due[i]) for i in indices]
    out["penalty"] = sum(
        units[i] * x * (2 if x > 5 else 1) for i, x in enumerate(delay)
    )
    waves = []
    for i in order:
        if not waves or due[i] > due[waves[-1][0]] + 3:
            waves.append([])
        waves[-1].append(i)
    out["waves"] = [(due[g[0]], due[g[-1]], sum(duration[i] for i in g)) for g in waves]
    pallets = []
    for i in indices:
        if not pallets or crop[i] != crop[i - 1] or pallets[-1][2] + duration[i] > 6:
            pallets.append((i, i, duration[i]))
        else:
            start, _, count = pallets[-1]
            pallets[-1] = (start, i, count + duration[i])
    out["pallets"] = pallets
    out["pools"] = []
    for (c, w), ids in _groups(indices, lambda i: (crop[i], kg[i])):
        saved = sum(duration[i] for i in ids) - (
            sum(units[i] for i in ids) + cap // w - 1
        ) // (cap // w)
        if saved:
            out["pools"].append((c, w, saved))
    items = [kg[i] for i in indices for _ in range(units[i])]
    stacks, first, best = [], [], []
    for w in items:
        if not stacks or stacks[-1] + w > cap:
            stacks.append(0)
        stacks[-1] += w
        j = next((k for k, x in enumerate(first) if x + w <= cap), len(first))
        if j == len(first):
            first.append(0)
        first[j] += w
    for w in sorted(items, reverse=True):
        j = max(
            (k for k, (x, _) in enumerate(best) if x + w <= cap),
            key=lambda k: best[k][0],
            default=len(best),
        )
        if j == len(best):
            best.append((0, 0))
        x, r = best[j]
        best[j] = (x + w, r + 1)
    out.update(stacks=stacks, first=first, best=best)
    out["return"] = []
    waiting = []
    for i in partial:
        j = max(
            (k for k in waiting if last[k] + last[i] <= cap),
            key=last.__getitem__,
            default=None,
        )
        if j is None:
            waiting.append(i)
        else:
            out["return"].append((j, i))
            waiting.remove(j)
    choices = {0: []}
    for i in indices:
        for total, ids in list(choices.items()):
            new = total + kg[i]
            if new <= cap:
                choices[new] = min(
                    choices.get(new, ids + [i]),
                    ids + [i],
                    key=lambda seq: (len(seq), seq),
                )
    out["sample"] = choices[max(choices)]
    out["split"] = min(
        range(1, n),
        key=lambda k: (
            max(sum(duration[:k]), sum(duration[k:])),
            abs(sum(mass[:k]) - sum(mass[k:])),
        ),
        default=None,
    )
    out["bottleneck"] = min(
        (
            (i, j)
            for i in indices
            for j in range(i, n)
            if sum(mass[i : j + 1]) >= 3 * cap
        ),
        key=lambda z: (z[1] - z[0], -sum(mass[z[0] : z[1] + 1])),
        default=None,
    )
    out["labels"] = [
        (crop[g[0]], 1 + sum(duration[: g[0]]), sum(duration[: g[-1] + 1]))
        for g in _runs(indices, crop.__getitem__)
    ]
    out["restock"] = []
    stock = 10
    for i in indices:
        stock -= duration[i]
        if stock < 0:
            bundles = (4 - stock) // 5
            stock += bundles * 5
            out["restock"].append((i, bundles, stock))
    return out


def _storage(records):
    out = {
        k: []
        for k in (
            "corrections summary mean exposure peaks jumps gaps excursions alarm recheck doors drift "
            "median crossings budget status spread dispatch stability thaw shifts forecast cooldown"
        ).split()
    }

    def kind(t):
        return -1 if t < 2 else int(t > 6)

    def distance(t):
        return max(0, 2 - t, t - 6)

    latest = max((a["minute"] for a in records), default=0)
    by_minute = {}
    hot_rooms = {}
    climbs, safe, dispatch = [], [], []
    for room, raw in _groups(records, lambda a: a["room"]):
        samples = []
        for t, edits in _groups(raw, lambda a: a["minute"]):
            x, door = edits[-1]["temp"], edits[-1]["open"]
            if len(edits) > 1:
                out["corrections"].append((room, t, len(edits) - 1, x))
            samples.append((t, x, door))
            by_minute.setdefault(t, {})[room] = x
        times, temps, doors = zip(*samples)
        n = len(samples)
        indices = range(n)
        sides = [kind(x) for x in temps]
        spans = [b - a for a, b in zip(times, times[1:])] + [0]
        total = sum(spans)
        out["summary"].append(
            (
                room,
                *(sum(spans[i] for i in indices if sides[i] == k) for k in (-1, 0, 1)),
            )
        )
        out["mean"].append(
            (
                room,
                sum(x * d for x, d in zip(temps, spans)) // total
                if total
                else temps[0],
            )
        )
        out["exposure"].append(
            (
                room,
                sum(distance(x) * d * (1 + o) for x, d, o in zip(temps, spans, doors)),
            )
        )
        p = max(indices, key=lambda i: (distance(temps[i]), sides[i]))
        if sides[p]:
            out["peaks"].append((room, times[p], temps[p]))
        active = False
        stable = 0
        for i in range(1, n):
            a, b = times[i - 1 : i + 1]
            delta = temps[i] - temps[i - 1]
            stable += int(abs(delta) <= 2)
            if abs(delta) >= 4 and b - a <= 5:
                out["jumps"].append((room, b, delta))
            if delta > 0:
                climbs.append((room, a, b, delta))
            if b - a > 6:
                out["gaps"].append((room, a, b))
            if sides[i] == sides[i - 1] and bool(sides[i]) != active:
                active = not active
                out["alarm"].append((room, b, "alarm" if active else "clear"))
        if n > 1:
            out["stability"].append((room, 100 * stable // (n - 1)))
            prediction = temps[-1] + 3 * (temps[-1] - temps[-2]) // spans[-2]
            out["forecast"].append((room, min(20, max(-10, prediction))))
        for g in _runs(indices, sides.__getitem__):
            start = times[g[0]]
            stop = times[g[-1]] + spans[g[-1]]
            if sides[g[0]] and stop - start >= 3:
                out["excursions"].append(
                    (room, start, stop, "hot" if sides[g[0]] > 0 else "cold")
                )
        for run in _runs(indices, lambda i: not doors[i] and not sides[i]):
            i, j = run[0], run[-1]
            if not doors[i] and not sides[i] and times[j] + spans[j] > times[i]:
                safe.append((room, times[i], times[j] + spans[j]))
        for g in _runs(indices, doors.__getitem__):
            if doors[g[0]] and g[-1] + 1 < n:
                out["doors"].append(
                    (room, times[g[0]], times[g[-1] + 1], max(temps[i] for i in g))
                )
        for run in _runs(range(1, n), lambda i: temps[i] > temps[i - 1]):
            i, j = run[0] - 1, run[-1]
            if len(run) >= 2 and temps[i + 1] > temps[i]:
                out["drift"].append((room, times[i], times[j]))
        for i in range(1, n - 1):
            if times[i + 1] - times[i - 1] <= 10:
                out["median"].append((room, times[i], sorted(temps[i - 1 : i + 2])[1]))
        unsafe = [i for i in indices if sides[i]]
        changes = 0
        for i, j in zip(unsafe, unsafe[1:]):
            changes += int(sides[i] != sides[j])
            if sides[i] < 0 < sides[j]:
                out["thaw"].append((room, times[i], times[j]))
        out["crossings"].append((room, changes))
        hot = []
        shifts = {}
        next_call = 0
        for i in unsafe:
            t = times[i]
            j = next((j for j in range(i + 1, n) if not sides[j]), None)
            if j is not None and times[j] - t <= 5:
                out["recheck"].append((room, t, times[j]))
            if sides[i] > 0 and t >= next_call:
                out["cooldown"].append((room, t))
                next_call = t + 8
            for minute in range(t, t + spans[i]):
                shift = 10 * (minute // 10)
                shifts[shift] = shifts.get(shift, 0) + 1
                if sides[i] > 0:
                    hot.append(minute)
                    hot_rooms.setdefault(minute, []).append(room)
        out["shifts"].extend((room, k, v) for k, v in shifts.items())
        if len(hot) >= 10:
            out["budget"].append((room, hot[9] + 1))
        status = (
            "stale"
            if latest - times[-1] > 5
            else "check"
            if sides[-1]
            else "close"
            if doors[-1]
            else "ok"
        )
        out["status"].append((room, status))
        if sides[-1]:
            dispatch.append((-distance(temps[-1]), times[-1], room))
    out["dispatch"] = [r for _, _, r in sorted(dispatch)]
    out["exposure"].sort(key=lambda z: -z[1])
    out["gaps"].sort(key=lambda z: z[1] - z[2])
    for t, rooms in sorted(by_minute.items()):
        coldest = min(rooms, key=rooms.get)
        hottest = max(rooms, key=rooms.get)
        if rooms[hottest] - rooms[coldest] >= 4:
            out["spread"].append((t, coldest, hottest))
    out["overlap"] = min(
        ((m, r) for m, r in hot_rooms.items() if len(r) >= 2),
        key=lambda z: (-len(z[1]), z[0]),
        default=None,
    )
    out["longest"] = max(safe, key=lambda z: z[2] - z[1], default=None)
    out["fastest"] = None
    best, duration = 0, 1
    for r, a, b, delta in sorted(climbs, key=lambda z: z[2] - z[1]):
        if delta * duration > best * (b - a):
            out["fastest"] = (r, a, b)
            best, duration = delta, b - a
    return out


def _grade_inputs():
    yield []
    yield [("pear", 89, 7, 4)]
    yield [
        ("fig", 90, 8, 3),
        ("pear", 89, 12, 1),
        ("fig", 150, 12, 1),
        ("pear", 135, 12, 1),
        ("pear", 150, 12, 1),
        ("pear", 300, 15, 1),
        ("fig", 90, 7, 4),
        ("fig", 89, 5, 6),
        ("fig", 130, 12, 0),
        ("fig", 150, 12, 1),
        ("fig", 165, 12, 1),
        ("plum", 90, 7, 0),
        ("plum", 90, 7, 0),
    ]
    yield [(c, 150, 12, 1) for c in "BBBAAACCDDDD"]
    yield [(c, 75, 6, 5) for c in "CABCBBAAA"]
    rng = Random(451)
    for k in range(9):
        rows = [
            ("plum", w, s, m)
            for w, s, m in [
                (130 + k, 12, 1),
                (150, 13, 1),
                (145, 12, 0),
                (220, 17, 1),
                (88, 14, 1),
                (120, 6, 4),
                (155, 14, 2),
                (165, 14, 1),
            ]
        ]
        for _ in range(16 + k):
            rows.append(
                (
                    rng.choice(["pear", "plum", "fig"]),
                    rng.choice([89, 90, 100, 130, 149, 150, 155, 165, 180, 205, 305]),
                    rng.choice([7, 8, 9, 12, 12, 13, 16]),
                    rng.choice([0, 0, 1, 1, 2, 3, 4]),
                )
            )
        if k % 2:
            rng.shuffle(rows)
        yield rows


def _packing_inputs():
    yield {"capacity": 10, "lots": []}
    yield {"capacity": 10, "lots": [("pear", 2, 5, 1)]}
    yield {
        "capacity": 10,
        "lots": [
            ("fig", 4, 2, 6),
            ("fig", 1, 2, 6),
            ("pear", 3, 5, 2),
            ("fig", 4, 3, 3),
            ("plum", 1, 5, 1),
            ("plum", 1, 5, 2),
        ],
    }
    yield {
        "capacity": 12,
        "lots": [
            ("pear", 10, 12, 0),
            ("pear", 1, 3, 5),
            ("pear", 1, 3, 6),
            ("fig", 2, 6, 5),
            ("plum", 14, 10, 7),
        ],
    }
    yield {
        "capacity": 10,
        "lots": [
            ("fig", 1, 3, 1),
            ("pear", 1, 3, 1),
            ("plum", 1, 4, 7),
            ("fig", 1, 7, 6),
        ],
    }
    rng = Random(452)
    for cap in (8, 9, 10, 11, 12, 14, 16, 18, 20):
        w = cap // 4
        rows = [
            ("fig", 1, w, 3),
            ("fig", 1, w, 2),
            ("plum", 2, w, 2),
            ("pear", 1, cap, 1),
        ]
        for _ in range(8):
            rows.append(
                (
                    rng.choice(["pear", "plum", "fig"]),
                    rng.randint(1, 9),
                    rng.randint(1, cap),
                    rng.randint(0, 24),
                )
            )
        rng.shuffle(rows)
        yield {"capacity": cap, "lots": rows}


def _storage_inputs():
    def record(room, minute, temp, door=False):
        return dict(room=room, minute=minute, temp=temp, open=door)

    yield []
    yield [record("B", 4, 0, True)]
    yield [
        record("A", 4, 10),
        record("A", 4, 0),
        record("A", 4, 6, True),
        record("B", 4, 10),
    ]
    yield [
        record(r, t, x)
        for r in "CBA"
        for t, x in [(0, 0), (7, 2), (8, 7), (9, 8), (18, 7), (20, 4), (21, 6)]
    ]
    yield [
        record("B", 9, 1),
        record("A", 0, -4),
        record("A", 10, 5),
        record("A", 11, 19),
        record("B", 10, -9),
        record("C", 10, 5),
        record("C", 0, 5),
        record("D", 10, 0),
        record("D", 0, 0),
    ]
    rng = Random(453)
    for k in range(9):
        rows = []
        for i, r in enumerate("CBA"):
            times = [0, 2, 5, 7, 10, 13, 19, 20, 22, 30, 31, 35, 44]
            temps = [rng.randint(-4, 11) for _ in times]
            if i == 0:
                temps[:8] = [0, 1, 2, 6, 7, 8, 10 + k, 2]
            else:
                temps[4:6] = [7 + i, 9 + i]
            for j, (t, x) in enumerate(zip(times, temps)):
                if i and j > 6:
                    t += rng.choice([0, 6])
                rows.append(record(r, t, x, bool(rng.randrange(2))))
            rows.extend(
                [record(r, 22, 10, True), record(r, 22, 1), record(r, 2, 2 + k)]
            )
        rng.shuffle(rows)
        yield rows


def cases():
    """Yield function name, one fresh argument and its expected result."""
    for prefix, generate, reference in (
        ("grade_", _grade_inputs, _grades),
        ("crate_", _packing_inputs, _packing),
        ("store_", _storage_inputs, _storage),
    ):
        for argument in generate():
            for name, expected in reference(argument).items():
                yield prefix + name, deepcopy(argument), expected

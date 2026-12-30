"""Expected results for frame restoration, gallery lighting and loan schedules."""
from collections import Counter, defaultdict
from itertools import combinations, groupby
from random import Random


def _rank(totals):
    return sorted(totals.items(), key=lambda row: (-row[1], row[0]))


def _frames(rows):
    active, starts, ends, paths, balances, cleared = {}, {}, {}, {}, {}, {}
    openings, workers, busy = (defaultdict(set) for _ in range(3))
    prior, backlog = {}, {}
    defects, output, moves, staffing, passes, scraps = (Counter() for _ in range(6))
    rejected, trace, passed, waste, returns, resets, redo = ([] for _ in range(7))
    repaired, scrapped, rescued = set(), set(), set()
    scrap_units = transit = 0
    peak = ()
    for i, (day, frame, bench, action, units) in sorted(enumerate(rows), key=lambda r: r[1][0]):
        cycle = active.get(frame)
        if cycle is None:
            accept = action == "open"
        else:
            current = paths[cycle][-1]
            accept = (
                action != "open"
                and (action == "move") == (bench != current)
                and (action != "pass" or balances[cycle] == 0)
            )
        if not accept:
            rejected.append(i)
        else:
            if action == "open":
                if frame in prior:
                    last = prior[frame]
                    resets.append((last, i, day - ends[last]))
                cycle = active[frame] = i
                openings[frame].add(i)
                starts[i] = day
                paths[i] = [bench]
                balances[i] = units
                defects[frame] += units
            elif action == "move":
                moves[current, bench] += 1
                if bench in paths[cycle]:
                    returns.append(i)
                paths[cycle].append(bench)
                transit += balances[cycle]
            elif action == "find":
                if not balances[cycle] and units:
                    redo.append(i)
                balances[cycle] += units
                defects[frame] += units
            elif action == "fix":
                done = min(balances[cycle], units)
                balances[cycle] -= done
                if done:
                    output[bench] += done
                    workers[frame].add(bench)
                    repaired.add(cycle)
                if done < units:
                    waste.append((i, units - done))
            else:
                prior[frame] = active.pop(frame)
                ends[cycle] = day
                if action == "pass":
                    passed.append((cycle, day - starts[cycle]))
                    passes[bench] += 1
                    if frame in scrapped:
                        rescued.add(frame)
                else:
                    scrap_units += balances[cycle]
                    scraps[bench] += 1
                    scrapped.add(frame)
            busy[day].add(frame)
            trace.append((i, cycle, balances[cycle]))
            if not balances[cycle]:
                cleared.setdefault(cycle, i)
            staffing |= Counter(paths[c][-1] for c in active.values())
        total = sum(balances[c] for c in active.values())
        if accept and (not peak or total > peak[1]):
            peak = (i, total)
        backlog[day] = (len(active), total)

    waiting = [(f, paths[c][-1], balances[c], c) for f, c in active.items()]
    waiting.sort(key=lambda row: (-row[2], starts[row[3]], row[3]))
    durations = [(c, end - starts[c]) for c, end in ends.items()]
    return {
        "rejected": rejected,
        "trace": trace,
        "waiting": waiting,
        "ready": sorted((b, f) for f, b, n, _ in waiting if n == 0),
        "passes": passed,
        "scrapped": scrap_units,
        "waste": sorted(waste),
        "output": _rank(output),
        "defects": sorted(defects.items()),
        "moves": sorted((a, b, n) for (a, b), n in moves.items()),
        "paths": sorted((c, tuple(route)) for c, route in paths.items()),
        "returns": returns,
        "repeat": sorted((f, len(ids)) for f, ids in openings.items() if len(ids) > 1),
        "resets": sorted(resets),
        "peak": peak,
        "staffing": sorted(staffing.items()),
        "redo": sorted(redo),
        "first_clear": sorted(cleared.items()),
        "slowest": min(durations, key=lambda row: (-row[1], row[0]), default=()),
        "busy": sorted((d, len(fs)) for d, fs in busy.items()),
        "stranded": sorted(f for f, c in active.items() if c not in repaired),
        "specialists": sorted((f, tuple(sorted(bs))) for f, bs in workers.items() if len(bs) > 1),
        "closures": sorted((b, passes[b], scraps[b]) for b in passes.keys() | scraps.keys()),
        "transit": transit,
        "backlog": sorted((d, *v) for d, v in backlog.items()),
        "rescues": sorted(rescued),
    }


def _spans(times):
    """Maximal half-open intervals of consecutive integers."""
    for _, run in groupby(enumerate(sorted(times)), lambda it: it[1] - it[0]):
        block = [t for _, t in run]
        yield block[0], block[-1] + 1


def _gaps(times):
    spans = list(_spans(times))
    return [(left[1], right[0]) for left, right in zip(spans, spans[1:])]


def _lights(rows):
    readings, minutes = defaultdict(dict), defaultdict(dict)
    discarded = []
    for i, (s, t, x) in enumerate(rows):
        if t in readings[s]:
            discarded.append(readings[s][t][0])
        readings[s][t] = i, x
    out = {name: [] for name in (
        "coverage exposure bands gaps alerts stable crossings shocks swing median dose windows "
        "plateaus flashes recovery overlap contrast unanimous variation clean"
    ).split()}
    excess = 0
    dark_pairs = Counter()
    dim_runs = []
    for s, data in sorted(readings.items()):
        # Later readings overwrite the tail of any earlier five-minute interval.
        values = {}
        for t, (_, x) in sorted(data.items()):
            values.update(dict.fromkeys(range(t, t + 5), x))
        for t, x in values.items():
            minutes[t][s] = x
        levels = sorted(values.values())
        bright = [t for t, x in values.items() if x > 100]
        normal = [t for t, x in values.items() if 20 <= x <= 100]
        dim = [t for t, x in values.items() if x < 20]
        gaps = _gaps(values)
        out["coverage"].append((s, len(levels)))
        out["exposure"].append((s, sum(levels)))
        excess += sum(values[t] - 100 for t in bright)
        out["bands"].append((s, len(dim), len(normal), len(bright)))
        out["gaps"].extend((s, a, b) for a, b in gaps)
        dim_runs.extend((s, a, b - a) for a, b in _spans(dim))
        for a, b in _spans(bright):
            if b - a >= 3:
                out["alerts"].append((s, a, b))
            if b - a == 1:
                out["flashes"].append((s, a))
            if a - 1 in values:
                out["crossings"].append((s, a))
            if b in normal:
                out["recovery"].append((s, b))
        out["stable"].append((s, max((b - a for a, b in _spans(normal)), default=0)))
        out["swing"].append((s, levels[-1] - levels[0]))
        out["median"].append((s, levels[(len(levels) - 1) // 2]))
        total = variation = 0
        windows = []
        for t, x in sorted(values.items()):
            if total < 500 <= total + x:
                out["dose"].append((s, t))
            total += x
            if t - 1 in values:
                change = x - values[t - 1]
                variation += abs(change)
                if abs(change) >= 50:
                    out["shocks"].append((s, t, change))
            if t + 1 in values and t + 2 in values:
                windows.append((s, t, x + values[t + 1] + values[t + 2]))
        out["windows"].append(min(windows, key=lambda row: (-row[2], row[1])))
        out["variation"].append((s, variation))
        for x in set(levels):
            for a, b in _spans(t for t in values if values[t] == x):
                if b - a >= 5:
                    out["plateaus"].append((s, a, b, x))
        if not gaps and len(normal) == len(values) and all(rows[i][0] != s for i in discarded):
            out["clean"].append(s)
    peak = ()
    for t, group in sorted(minutes.items()):
        xs = group.values()
        bright = tuple(sorted(s for s in group if group[s] > 100))
        if len(bright) >= 2:
            out["overlap"].append((t, bright))
        if not peak or sum(xs) > peak[1]:
            peak = (t, sum(xs))
        if len(group) >= 2:
            out["contrast"].append((t, max(xs) - min(xs)))
        if len(group) == len(readings) and min(xs) >= 20 and max(xs) <= 100:
            out["unanimous"].append(t)
        dark_pairs.update(combinations(sorted(s for s in group if group[s] < 20), 2))
    out.update(corrections=discarded, peak=peak, excess=excess, blackouts=_gaps(minutes),
               pairs=[(*pair, n) for pair, n in dark_pairs.items()],
               longest=min(dim_runs, key=lambda row: (-row[2], row[1], row[0]), default=()))
    for rows_out in out.values():
        if isinstance(rows_out, list):
            rows_out.sort()
    out["exposure"].sort(key=lambda row: (-row[1], row[0]))
    return out


def _loans(rows):
    def conflicts(i, j):
        p, m, a, b, _ = rows[i]
        q, n, c, d, _ = rows[j]
        return (p == q or m == n) and a < d and c < b

    duration = [b - a for _, _, a, b, _ in rows]
    value = [days * row[4] for days, row in zip(duration, rows)]
    indices = range(len(rows))
    awarded, causes = [], []
    denied = {}
    pressure, loyalty, spend, days = (Counter() for _ in range(4))
    pieces, museums, calendar = (defaultdict(list) for _ in range(3))
    for i in sorted(indices, key=lambda i: (-rows[i][4], duration[i], i)):
        p, m, a, b, rate = rows[i]
        blockers = tuple(j for j in awarded if conflicts(i, j))
        if blockers:
            denied[i] = blockers
            pressure.update(blockers)
            same_piece = any(rows[j][0] == p for j in blockers)
            same_museum = any(rows[j][1] == m for j in blockers)
            reason = "both" if same_piece and same_museum else "piece" if same_piece else "museum"
            causes.append((i, reason))
            continue
        awarded.append(i)
        pieces[p].append((a, i))
        museums[m].append((a, i))
        spend[m] += value[i]
        days[p] += b - a
        loyalty[p, m] += 1
        for d in range(a, b):
            calendar[d].append(i)
    idle = 0
    tours, changes, repeats, switches, gaps, streaks = ([] for _ in range(6))
    rivals = Counter()
    for p, schedule in sorted(pieces.items()):
        indices_by_time = [i for _, i in sorted(schedule)]
        route = tuple(rows[i][1] for i in indices_by_time)
        tours.append((p, route))
        rivals.update(combinations(sorted(set(route)), 2))
        seen = set()
        for i, j in zip(indices_by_time, indices_by_time[1:]):
            gap = rows[j][2] - rows[i][3]
            idle += gap
            seen.add(rows[i][1])
            if rows[i][1] != rows[j][1]:
                if gap == 0:
                    changes.append((p, i, j))
                if rows[j][1] in seen:
                    repeats.append(j)
    for m, schedule in sorted(museums.items()):
        occupied = [d for _, i in schedule for d in range(rows[i][2], rows[i][3])]
        gaps.extend((m, a, b) for a, b in _gaps(occupied))
        streaks.append((m, max(b - a for a, b in _spans(occupied))))
        ordered = sorted(schedule)
        for (_, i), (a, j) in zip(ordered, ordered[1:]):
            if rows[i][3] == a and rows[i][0] != rows[j][0]:
                switches.append((a, m, rows[i][0], rows[j][0]))
    return {
        "awards": awarded,
        "denials": sorted(denied.items()),
        "causes": sorted(causes),
        "pressure": _rank(pressure),
        "lost": sum(value[i] for i in denied),
        "value": sum(spend.values()),
        "calendar": sorted((d, tuple(sorted(ids))) for d, ids in calendar.items()),
        "daily": sorted((d, sum(rows[i][4] for i in ids)) for d, ids in calendar.items()),
        "high": min(((d, len(ids)) for d, ids in calendar.items()),
                    key=lambda row: (-row[1], row[0]), default=()),
        "richest": min(((i, value[i]) for i in awarded), key=lambda row: (-row[1], row[0]), default=()),
        "piece_days": _rank(days),
        "spend": sorted(spend.items()),
        "tours": tours,
        "changes": sorted(changes),
        "gaps": sorted(gaps),
        "idle": idle,
        "streaks": streaks,
        "loyalty": sorted((*pair, count) for pair, count in loyalty.items() if count > 1),
        "excluded": sorted({r[0] for r in rows} - pieces.keys()),
        "partial": sorted(museums.keys() & {rows[i][1] for i in denied}),
        "split": sorted(i for i, blocked in denied.items() if len(blocked) > 1),
        "festival": list(_spans(d for d, ids in calendar.items() if len(ids) >= 2)),
        "switches": sorted(switches),
        "repeats": sorted(repeats),
        "rivals": sorted((*pair, count) for pair, count in rivals.items()),
        "unopposed": sorted(i for i in awarded if not any(i != j and conflicts(i, j) for j in indices)),
    }


def _frame_inputs():
    yield []
    yield [(1, "a", "x", "fix", 1)]
    yield [(0, "b", "y", "open", 0)]
    yield [(0, "a", "x", "open", 0), (0, "a", "x", "pass", 9),
           (0, "a", "x", "open", 7), (0, "a", "x", "fix", 2)]
    yield [(4, "a", "x", "pass", 0), (3, "a", "x", "scrap", 2),
           (1, "a", "x", "open", 6), (4, "a", "x", "open", 0),
           (4, "a", "x", "pass", 0), (1, "b", "x", "open", 6)]
    yield [(2, "b", "x", "open", 5), (1, "c", "y", "open", 5),
           (2, "a", "x", "open", 5), (2, "c", "x", "move", 0)]
    yield [(d, "g", b, action, u) for d, (b, action, u) in enumerate([
        ("x", "open", 5), ("x", "pass", 0), ("x", "fix", 2), ("y", "move", 0),
        ("y", "move", 1), ("x", "fix", 4), ("y", "fix", 5), ("y", "find", 3),
        ("x", "move", 0), ("x", "find", 2), ("x", "fix", 8), ("x", "pass", 0),
    ])]
    for frames in ("db", "cba"):
        yield [(day, f, "y", action, n) for f in frames for day, action, n in [
            (5, "open", 1), (5, "fix", 0), (0, "open", 4), (2, "scrap", 1),
            (3, "open", 0), (3, "find", 0), (4, "pass", 0),
        ]]
    rng = Random(711)
    for k in range(12):
        records = []
        for f in "cab"[:1 + k % 3]:
            day = rng.randrange(4)
            for _ in range(1 + k % 4):
                b = rng.choice("xyz")
                records.append((day, f, b, "open", rng.randrange(7)))
                for _ in range(6):
                    day += rng.randint(1, 3)
                    op = rng.choice(["move", "fix", "fix", "find", "pass", "open"])
                    target = rng.choice("xyz") if op == "move" else b
                    records.append((day, f, target, op, rng.randrange(8)))
                    if op == "move":
                        b = target
                day += 1
                if rng.randrange(3):
                    records.append((day, f, b, "scrap", 0))
                day += 1
        rng.shuffle(records)
        yield records


def _light_inputs():
    yield []
    yield [("a", 3, 0)]
    yield [("b", 1, 100)]
    yield [("b", 1, 100), ("a", 1, 20), ("b", 6, 100), ("a", 6, 20)]
    yield [("b", 0, 1), ("b", 0, 101), ("b", 0, 20), ("b", 6, 19)]
    yield [("c", t, x) for t, x in enumerate([0, 101, 51, 1, 120, 120, 101, 100])]
    yield [("a", 9, 50), ("b", 0, 50), ("a", 1, 50), ("b", 10, 50)]
    yield [(s, t, x) for s in "cba" for t, x in [(9, 101), (2, 19), (4, 0), (15, 0)]]
    yield [("c", 8, 65), ("c", 3, 20), ("a", 3, 80), ("a", 9, 80)]
    yield [("d", 1, 50), ("b", 1, 50), ("d", 1, 50), ("a", 4, 50), ("c", 3, 50)]
    rng = Random(323)
    for k in range(12):
        yield [(rng.choice("cba"[:1 + k % 3]), rng.randrange(26),
                rng.choice([0, 5, 19, 20, 49, 50, 99, 100, 101, 149, 150, 500]))
               for _ in range(4 + 3 * k)]


def _loan_inputs():
    yield []
    yield [("c", "y", 3, 4, 0)]
    yield [("a", "x", 0, 3, 4)] * 3
    yield [("a", "x", 2, 5, 1), ("a", "y", 2, 4, 1), ("b", "x", 4, 5, 1)]
    yield [("a", "x", 0, 3, 5), ("b", "x", 0, 3, 5), ("a", "z", 1, 2, 4)]
    yield [("a", "x", 3, 4, 0), ("a", "y", 2, 3, 0), ("a", "x", 0, 2, 0),
           ("b", "y", 0, 2, 0), ("b", "x", 2, 3, 0), ("a", "x", 5, 7, 2)]
    yield [("a", "x", 3, 5, 9), ("b", "z", 1, 4, 6), ("b", "x", 0, 8, 2),
           ("b", "y", 5, 7, 8), ("c", "x", 6, 8, 9), ("a", "y", 7, 9, 0)]
    yield [(p, "w", 0, 4, i) for i, p in enumerate("abcd")]
    yield [("a", "x", 0, 4, 2), ("b", "x", 0, 1, 5), ("c", "x", 2, 4, 4)]
    rng = Random(824)
    for k in range(12):
        rows = []
        for _ in range(4 + 3 * k):
            start = rng.randrange(15)
            rows.append((rng.choice("abcd"), rng.choice("wxyz"), start,
                         start + rng.randint(1, 5), rng.randrange(6)))
        yield rows


def cases():
    for prefix, inputs, evaluate in [
        ("frame", _frame_inputs, _frames),
        ("light", _light_inputs, _lights),
        ("loan", _loan_inputs, _loans),
    ]:
        for rows in inputs():
            for report, answer in evaluate(rows).items():
                yield f"{prefix}_{report}", rows.copy(), answer

"""Deterministic reference cases for the canal reporting backlog."""

from collections import Counter, defaultdict
from itertools import combinations, groupby
from random import Random


def pairwise(values):
    items = list(values)
    return zip(items, items[1:])


def _pick(rows):
    return min(rows, key=lambda row: (-row[-1], row), default=None)


def _median(values):
    return sorted(values)[(len(values) - 1) // 2]


def _run(flags):
    return max((len(list(g)) for flag, g in groupby(flags) if flag), default=0)


def _locks(rows):
    horizon = max((r[0] for r in rows), default=0)
    queues = {r[1]: {} for r in rows}
    peak = dict.fromkeys(queues, (0, 0))
    last, active, skips = Counter(), Counter(), Counter()
    joins, front, pressure, faults = Counter(), Counter(), Counter(), Counter()
    rejects, gone, flags = defaultdict(Counter), defaultdict(list), defaultdict(list)
    passed, resets = [], []
    routes = defaultdict(set)
    load = 0

    def advance(lock, time):
        nonlocal load
        q = queues[lock]
        delta = time - last[lock]
        last[lock] = time
        if q:
            front[lock, next(iter(q))] += delta
            active[lock] += delta
        if len(q) >= 2:
            load += delta

    for t, k, b, a in sorted(rows, key=lambda row: row[0]):
        advance(k, t)
        q = queues[k]
        head = next(iter(q), None)
        if a == 'join' and b not in q:
            q[b] = t
            joins[k, b] += 1
            if len(q) > peak[k][0]:
                peak[k] = (len(q), t)
        elif a == 'pass' and b == head:
            passed.append((t, k, b, t - q.pop(b)))
            routes[b].add(k)
        elif a == 'leave' and b in q:
            skips[k] += list(q).index(b)
            gone[k, b].append(t - q.pop(b))
        else:
            faults[k, b] += 1
            rejects[k][a] += 1
            if a == 'join' and b == head:
                pressure[k, b] += 1
            flags[k].append(False)
            continue
        flags[k].append(True)
        if not q:
            resets.append((k, t))
    for k in queues:
        advance(k, horizon)
    pending = [(k, b, horizon - t) for k, q in queues.items() for b, t in q.items()]
    waits = defaultdict(list)
    count = Counter()
    for t, k, b, w in passed:
        waits[k].append(w)
        count[b] += 1
    done = set(waits)
    abandoned = [(k, b, sum(v)) for (k, b), v in gone.items()]
    exposure, leaves = Counter(), Counter()
    for (k, b), v in gone.items():
        leaves[k] += len(v)
    for k, b, w in pending + abandoned:
        exposure[k] += w
    return dict(
        lines=[(k, list(q)) for k, q in queues.items()],
        peaks=[(k, *v) for k, v in peak.items()],
        rejects=[(k, *(rejects[k][a] for a in ('join', 'leave', 'pass'))) for k in queues],
        faults=[(*p, n) for p, n in faults.items()],
        service=[(k, len(waits[k]), leaves[k], len(q)) for k, q in queues.items()],
        passages=passed,
        abandoned=abandoned,
        pending=pending,
        oldest=_pick(pending),
        slowest=_pick((k, b, w) for t, k, b, w in passed),
        repeat=[(b, n) for b, n in count.items() if n >= 2],
        routes=[(b, sorted(r)) for b, r in routes.items() if len(r) >= 2],
        exposure=[(k, exposure[k] + sum(waits[k])) for k in queues],
        load=load,
        active=list(active.items()) + [(k, 0) for k in queues if k not in active],
        front=[(*p, n) for p, n in front.items() if n],
        resets=resets,
        retries=[(*p, n) for p, n in joins.items() if n >= 2],
        medians=[(k, _median(waits[k])) for k in done],
        spread=[(k, max(waits[k]) - min(waits[k])) for k in done],
        streaks=[(k, _run(v)) for k, v in flags.items()],
        skips=[(k, skips[k]) for k in queues],
        pressure=[(*p, n) for p, n in pressure.items()],
        busiest=_pick((k, len(waits[k])) for k in done),
    )


def _depths(rows):
    stations = defaultdict(dict)
    counts, shallow = Counter(), Counter()
    for t, k, d in rows:
        stations[k][t] = d
        counts[k] += 1
    horizon = max((t for t, k, d in rows), default=0)
    out = {key: [] for key in (
        'latest edits range net median mode exposure integral entries escapes spells flat '
        'rising turns variation jumps gaps records rebound sync'
    ).split()}
    deficit = 0
    drops, steps = [], []
    for k, readings in stations.items():
        t = sorted(readings)
        d = [readings[x] for x in t]
        widths = [b - a for a, b in pairwise(t + [horizon])]
        diff = [b - a for a, b in pairwise(d)]
        freq = Counter(d)
        mode = min(freq, key=lambda x: (-freq[x], x))
        out['latest'].append((k, t[-1], d[-1]))
        out['edits'].append((k, counts[k] - len(t)))
        out['range'].append((k, min(d), max(d), t[d.index(min(d))]))
        out['net'].append((k, d[-1] - d[0]))
        out['median'].append((k, _median(d)))
        out['mode'].append((k, mode, freq[mode]))
        out['integral'].append((k, sum(x * w for x, w in zip(d, widths))))
        out['exposure'].append((k, sum(w for x, w in zip(d, widths) if x < 5)))
        out['flat'].append((k, max(len(list(g)) for _, g in groupby(d))))
        out['rising'].append((k, _run(x > 0 for x in diff)))
        out['variation'].append((k, sum(map(abs, diff))))
        out['rebound'].append((k, max(x - min(d[:i+1]) for i, x in enumerate(d))))
        for i, x in enumerate(d):
            row = (k, t[i], x)
            if x < 5:
                shallow[t[i]] += 1
                deficit += (5 - x) * widths[i]
                if i == 0 or d[i-1] >= 5:
                    start = t[i]
                    out['entries'].append((k, start))
                if i == len(d)-1 or d[i+1] >= 5:
                    out['spells'].append((k, start, t[i] + widths[i] - start))
            elif i and d[i-1] < 5:
                out['escapes'].append(row)
            if i and x < min(d[:i]):
                out['records'].append(row)
            if 0 < i < len(d)-1 and diff[i-1] * diff[i] < 0:
                out['turns'].append(row)
        for i, change in enumerate(diff):
            steps.append((k, t[i], widths[i]))
            if widths[i] > 6:
                out['gaps'].append(steps[-1])
            if change < 0:
                drops.append((k, t[i+1], -change))
            if abs(change) >= 4:
                out['jumps'].append((k, t[i+1], change))
    out['sync'] = [(t, n) for t, n in shallow.items() if n >= 2]
    out.update(deficit=deficit, worst=_pick(out['spells']), drop=_pick(drops), sparse=_pick(steps))
    return out


def _blocks(minutes):
    for _, g in groupby(enumerate(sorted(minutes)), lambda p: p[1] - p[0]):
        times = [t for _, t in g]
        yield times[0], times[-1] + 1


def _gaps(minutes):
    return [(a, b - a) for (_, a), (b, _) in pairwise(_blocks(minutes))]


def _work(rows):
    reaches = defaultdict(list)
    crews = defaultdict(lambda: defaultdict(list))
    for r, c, a, b in rows:
        reaches[r].append((c, a, b))
        for t in range(a, b):
            crews[c][t].append(r)
    out = {key: [] for key in (
        'blocks gaps union waste peak staff solo shared self split pairs crew routes '
        'exclusive first last double repeat cross windows'
    ).split()}
    covered, dense = [], []
    for r, jobs in reaches.items():
        minutes = defaultdict(list)
        for c, a, b in jobs:
            for t in range(a, b):
                minutes[t].append(c)
        covered.append(set(minutes))
        n = {t: len(v) for t, v in minutes.items()}
        m = {t: len(set(v)) for t, v in minutes.items()}
        out['blocks'].extend((r, a, b) for a, b in _blocks(minutes))
        out['gaps'].extend((r, a, d) for a, d in _gaps(minutes))
        out['union'].append((r, len(minutes)))
        out['waste'].append((r, sum(n.values()) - len(minutes)))
        for key, counts in [('peak', n), ('staff', m)]:
            t = min(counts, key=lambda x: (-counts[x], x))
            out[key].append((r, counts[t], t))
        out['solo'].append((r, sum(x == 1 for x in n.values())))
        out['shared'].append((r, sum(x >= 2 for x in m.values())))
        out['double'].extend((r, a, b-a) for a, b in _blocks(t for t in n if n[t] >= 2))
        dense.extend((r, a, b-a) for a, b in _blocks(t for t in m if m[t] >= 2))
        pairs = Counter(p for v in minutes.values() for p in combinations(sorted(set(v)), 2))
        out['pairs'].extend((r, *p, v) for p, v in pairs.items())
        for c in {j[0] for j in jobs}:
            out['exclusive'].append((r, c, sum(set(v) == {c} for v in minutes.values())))
        for key, i, pick in [('first', 1, min), ('last', 2, max)]:
            x = pick(j[i] for j in jobs)
            out[key].append((r, x, sorted({j[0] for j in jobs if j[i] == x})))
        cross = sum(c != f and a < y and x < b for (c, a, b), (f, x, y) in combinations(jobs, 2))
        out['cross'].append((r, cross))
    for c, times in crews.items():
        out['self'].append((c, sum(len(v) >= 2 for v in times.values())))
        out['split'].append((c, sum(len(set(v)) >= 2 for v in times.values())))
        out['crew'].append((c, len(times)))
        out['routes'].append((c, sorted({r for v in times.values() for r in v})))
    out['repeat'] = [(*j, n) for j, n in Counter(rows).items() if n >= 2]
    out['windows'] = _gaps(set().union(*covered))
    out.update(longest=_pick((r, a, b-a) for r, a, b in out['blocks']),
               pause=_pick(out['gaps']), dense=_pick(dense),
               system=len(set.intersection(*covered)) if covered else 0)
    return out


def _samples():
    yield [], [], []
    yield [(5, 'x', 'a', 'leave')], [(7, 'x', 5)], [('x', 'a', 239, 240)]
    yield [(0, 'x', 'a', 'join')], [(0, 'x', -3)], [('x', 'a', 0, 1)] * 3
    yield (
        [(t, k, 'a', a) for k in ('z', 'x') for t, a in enumerate(
            'join join pass join pass join leave join'.split())],
        [(t, k, d) for k in ('z', 'x') for t, d in
         [(13, 5), (0, 4), (6, 8), (6, 0), (20, 1), (21, 5), (23, 3)]],
        [(k, c, a, b) for k in ('z', 'x') for c, a, b in
         [('b', 5, 8), ('a', 0, 5), ('b', 0, 5), ('b', 0, 5), ('a', 11, 16)]],
    )
    yield (
        [(t, 'k', b, a) for t, b, a in [
            (8, 'a', 'pass'), (1, 'a', 'join'), (1, 'b', 'join'), (2, 'b', 'pass'),
            (2, 'b', 'join'), (3, 'b', 'leave'), (8, 'a', 'join'), (8, 'a', 'leave')]],
        [(i, 'x', d) for i, d in enumerate([2, 2, 2, 4, 5, 6, 5, 1, 1, -5])],
        [('k', 'c', 0, 4), ('y', 'c', 3, 5), ('y', 'a', 5, 8), ('k', 'c', 10, 13)],
    )
    rng = Random(417)
    for size in [4, 8, 9, 13, 19, 27, 33, 45, 53, 60, 77, 87]:
        locks, depths, jobs = [], [], []
        for _ in range(size):
            k = rng.choice(('west', 'canal', 'east'))
            b = rng.choice(('eel', 'dace', 'pike', 'ray'))
            t = rng.randrange(41)
            locks.append((t, k, b, rng.choice(('join', 'join', 'leave', 'pass', 'pass'))))
            depths.append((t, k, rng.randrange(-2, 12)))
            jobs.append((k, b, t, t + rng.randint(1, 7)))
        yield locks, depths, jobs + jobs[:size // 8]


def cases():
    """Yield a fresh list of immutable input records for each report and sample."""
    for sample in _samples():
        for (prefix, reference), rows in zip(
            [('lock', _locks), ('depth', _depths), ('work', _work)], sample
        ):
            for suffix, value in reference(rows).items():
                yield prefix + '_' + suffix, list(rows), sorted(value) if isinstance(value, list) else value

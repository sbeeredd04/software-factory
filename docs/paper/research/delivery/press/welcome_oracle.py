"""Deterministic printshop production cases. Each reducer replays one event list."""

from collections import Counter
from random import Random


def _leaders(values):
    peak = max(values.values(), default=0)
    return sorted(k for k, v in values.items() if v == peak and peak)


def _roll(events):
    grade, free, held, used, returned, peaks, jobs = {}, {}, {}, {}, {}, {}, {}
    locked = set()
    picks, failed, drops, prints, splits, history = [], [], [], [], [], []
    peak = 0
    for i, (op, key, *args) in enumerate(events):
        if op == "add":
            g, n = args
            grade[key] = g
            free[key] = n
            held[key] = used[key] = returned[key] = 0
            peaks.setdefault(g, 0)
        elif op == "lock":
            locked.add(key)
        elif op == "unlock":
            locked.discard(key)
        elif op == "book":
            g, n = args
            pool = [r for r in free if grade[r] == g and r not in locked and free[r]]
            short = n - sum(free[r] for r in pool)
            if short > 0:
                failed.append((i, short))
            else:
                jobs[key] = {}
                while n:
                    r = min(pool, key=lambda r: (free[r] < n, free[r] if free[r] >= n else -free[r], r))
                    take = min(n, free[r])
                    jobs[key][r] = take
                    picks.append((i, key, r, take))
                    held[r] += take
                    free[r] -= take
                    pool.remove(r)
                    n -= take
                if len(jobs[key]) > 1:
                    splits.append((i, key))
        elif key in jobs:
            (drops if op == "drop" else prints).append((i, key))
            for r, n in jobs.pop(key).items():
                held[r] -= n
                if op == "drop":
                    free[r] += n
                    returned[r] += n
                else:
                    used[r] += n
        peak = max(peak, sum(held.values()))
        for g in peaks:
            peaks[g] = max(peaks[g], sum(held[r] for r in grade if grade[r] == g))
        history.append(sum(free[r] for r in grade if r not in locked))
    return dict(
        free=sorted(free.items()), held=sorted(held.items()), used=sorted(used.items()),
        stock=sorted((g, sum(free[r] for r in grade if grade[r] == g and r not in locked)) for g in peaks),
        locked=sorted(locked), bookings=sorted((j, r, n) for j in jobs for r, n in jobs[j].items()),
        picks=picks, rejected=[i for i, _ in failed], shortfall=failed, cancelled=drops,
        finished=prints, splits=splits, volume=sum(used.values()), peak=peak,
        pressure=sorted(peaks.items()), idle=sorted(set(free) - {p[2] for p in picks}),
        depleted=sorted(r for r in used if not free[r] and not held[r]),
        returns=sorted(returned.items()), history=history, top=_leaders(used),
    )


def _ink(events):
    color, expiry, left, used, loss = {}, {}, {}, {}, {}
    demand, held, opened = Counter(), set(), set()
    pulls, short, waste, empty, trace, multi, first = [], [], [], [], [], [], []
    day = peak = hold_loss = 0
    for i, (op, key, *args) in enumerate(events):
        if op == "mix":
            c, n, life = args
            color[key], left[key], expiry[key], used[key] = c, n, day + life, 0
            loss.setdefault(c, 0)
        elif op == "day":
            day += key
            for b in sorted(left, key=lambda b: (expiry[b], b)):
                if left[b] and expiry[b] <= day:
                    waste.append((i, b, left[b]))
                    loss[color[b]] += left[b]
                    if b in held:
                        hold_loss += left[b]
                    left[b] = 0
        elif op == "hold" and left.get(key):
            held.add(key)
        elif op == "clear":
            held.discard(key)
        elif op == "draw":
            n, = args
            demand[key] += n
            before = len(pulls)
            for b in sorted(left, key=lambda b: (expiry[b], b)):
                if not n or b in held or color[b] != key or not left[b]:
                    continue
                if b not in opened:
                    first.append((i, b))
                    opened.add(b)
                    expiry[b] = min(expiry[b], day + 2)
                take = min(n, left[b])
                pulls.append((i, b, take))
                used[b] += take
                left[b] -= take
                n -= take
                if not left[b]:
                    empty.append(b)
            if n:
                short.append((i, n))
            if len(pulls) - before > 1:
                multi.append(i)
        trace.append(sum(left[b] for b in left if b not in held))
        peak = max(peak, sum(left.values()))
    live = {b for b in left if left[b]}
    soon = min((expiry[b] for b in live), default=0)
    return dict(
        day=day, live=sorted((b, expiry[b], left[b]) for b in live),
        open=sorted(live & opened), held=sorted(live & held),
        supply=sorted((c, sum(left[b] for b in live - held if color[b] == c)) for c in loss),
        pulls=pulls, shortages=short, waste=waste, loss=sorted(loss.items()), empty=empty,
        consumed=sorted(used.items()), rush=sorted(b for b in live - held if expiry[b] == day + 1),
        trace=trace, peak=peak, spoiled=sum(loss.values()), multisource=multi, firstuse=first,
        demand=sorted(demand.items()), soon=sorted(b for b in live if expiry[b] == soon),
        hold_loss=hold_loss,
    )


def _layout(tokens, width):
    lines, wraps, row = [], [], []
    used = 0
    for i, word in tokens:
        if word is None or (row and used + 1 + len(word) > width):
            lines.append(row)
            row, used = [], 0
            if word is None:
                continue
            wraps.append(i)
        used += len(word) + int(bool(row))
        row.append((i, word))
    if row:
        lines.append(row)
    return lines, wraps


def _type(events):
    width, height = 10, 3
    tokens, history, shrinks, erased, rows, wraps = [], [], [], [], [], []
    pages = 0
    for i, (op, *args) in enumerate(events):
        if op == "frame":
            width, height = args
        elif op == "erase":
            erased.append((i, min(len(tokens), args[0])))
            del tokens[-args[0]:]
        else:
            tokens.append((i, args[0] if op == "word" else None))
        rows, wraps = _layout(tokens, width)
        previous, pages = pages, (len(rows) + height - 1) // height
        if pages < previous:
            shrinks.append(i)
        history.append((len(rows), pages))
    lines = [" ".join(w for _, w in row) for row in rows]
    widths = list(map(len, lines))
    spans, loc, echoes = {}, [], []
    counts = [0] * pages
    for line, row in enumerate(rows, 1):
        page = (line - 1) // height + 1
        counts[page - 1] += len(row)
        if line > 1 and row and rows[line - 2] and row[0][1] == rows[line - 2][0][1]:
            echoes.append(line)
        col = 1
        for i, word in row:
            loc.append((i, page, line, col))
            spans.setdefault(word, [line, line])[1] = line
            col += len(word) + 1
    return dict(
        lines=lines, pages=[(p, (p - 1)*height + 1, min(len(rows), p*height)) for p in range(1, pages+1)],
        widths=widths, overflow=[(j, n-width) for j, n in enumerate(widths, 1) if n > width],
        blanks=[j for j, n in enumerate(widths, 1) if not n],
        ragged=sum(max(width - n, 0)**2 for n in widths), words=list(map(len, rows)),
        locations=loc, spans=sorted((w, a, b) for w, (a, b) in spans.items()), echoes=echoes,
        full=[j for j, n in enumerate(widths, 1) if n == width],
        widest=[j for j, n in enumerate(widths, 1) if n == max(widths)], wraps=wraps,
        dense=[j for j, n in enumerate(counts, 1) if n == max(counts)],
        glyphs=sum(len(w) for _, w in tokens if w), short=[pages] if len(rows) % height else [],
        history=history, peak=max((p for _, p in history), default=0), shrinks=shrinks, erased=erased,
    )


def _press(events):
    capacity, wear, totals, cycles, queue = {}, {}, {}, {}, {}
    runs, misses, blocked, oversize, auto, manual, repairs, waits, trace, switches = ([] for _ in range(10))
    peak = lost = 0
    for i, (op, k, *args) in enumerate(events):
        idle = capacity.keys() - queue.keys()
        if op == "install":
            limit, = args
            capacity[k] = limit
            wear[k] = totals[k] = cycles[k] = 0
        elif op == "run":
            fit = [m for m in idle if capacity[m] - wear[m] >= k]
            if fit:
                m = min(fit, key=lambda m: (wear[m], wear[m] - capacity[m], m))
                if runs and runs[-1][1] != m:
                    switches.append(i)
                runs.append((i, m, k))
                wear[m] += k
                totals[m] += k
                if wear[m] == capacity[m]:
                    queue[m] = i
                    auto.append((i, m))
            else:
                misses.append((i, k))
                (oversize if idle else blocked).append(i)
        elif op == "stop" and k in idle:
            manual.append((i, k))
            lost += capacity[k] - wear[k]
            queue[k] = i
        elif op == "fix":
            for m in list(queue)[:k]:
                repairs.append((i, m, wear[m]))
                waits.append((m, i - queue.pop(m)))
                cycles[m] += 1
                wear[m] = 0
        peak = max(peak, len(queue))
        trace.append(sum(capacity[m] - wear[m] for m in capacity if m not in queue))
    return dict(
        wear=sorted(wear.items()), ready=sorted((m, capacity[m] - wear[m]) for m in capacity if m not in queue),
        queue=list(queue), runs=runs, misses=misses, blocked=blocked, oversize=oversize, auto=auto,
        manual=manual, repairs=repairs, waits=waits, longest=max((w for _, w in waits), default=0),
        lost=lost, totals=sorted(totals.items()), leaders=_leaders(totals), cycles=sorted(cycles.items()),
        peak=peak, trace=trace, switches=switches, backlog=[(m, len(events)-1-t) for m, t in queue.items()],
    )


def _sheet(events):
    pool, jobs = {}, {}
    cuts, rotated, misses, births, scrap, exact, forks, history = ([] for _ in range(8))
    serial = deepest = 0
    for i, (op, w, h) in enumerate(events):
        if op == "stock":
            serial += 1
            pool[serial] = w, h, serial, 0
            jobs[serial] = 0
        else:
            fit = [(a*b, a-x, p, turn, x, y) for p, (a, b, _, _) in pool.items()
                   for turn, x, y in [(0, w, h), (1, h, w)] if x <= a and y <= b]
            if not fit:
                misses.append((i, w*h))
            else:
                area, _, p, turn, x, y = min(fit)
                a, b, root, depth = pool.pop(p)
                cuts.append((i, p, x, y))
                jobs[root] += 1
                if turn:
                    rotated.append(i)
                if area == x*y:
                    exact.append(i)
                before = serial
                for u, v in [(a-x, y), (a, b-y)]:
                    if not u*v:
                        continue
                    if min(u, v) < 2:
                        scrap.append((i, u, v))
                    else:
                        serial += 1
                        pool[serial] = u, v, root, depth+1
                        deepest = max(deepest, depth+1)
                        births.append((i, serial, p))
                if serial == before + 2:
                    forks.append(i)
        history.append((len(pool), sum(a*b for a, b, _, _ in pool.values())))
    left = {r: 0 for r in jobs}
    for a, b, r, _ in pool.values():
        left[r] += a*b
    result = dict(
        pool=sorted((p, a, b) for p, (a, b, _, _) in pool.items()),
        origins=sorted((p, r, d) for p, (_, _, r, d) in pool.items()),
        cuts=cuts, rotated=rotated, misses=misses, births=births, scrap=scrap,
        waste=sum(a*b for _, a, b in scrap), left=sum(left.values()), exact=exact,
        forks=forks, stock=sorted(left.items()), jobs=sorted(jobs.items()),
        exhausted=sorted(r for r in left if not left[r]),
        largest=_leaders({p: a*b for p, (a, b, _, _) in pool.items()}), deepest=deepest,
        peak=max((n for n, _ in history), default=0), history=history,
        squares=sorted(p for p, (a, b, _, _) in pool.items() if a == b),
    )
    result["yield"] = sum(x*y for _, _, x, y in cuts)
    return result


def _proof(events):
    version, quorum, start, votes, sealed, activity = Counter(), {}, {}, {}, set(), Counter()
    changes, flips, gains, losses, stamps, failed, waits, trace = ([] for _ in range(8))
    discarded = 0

    def ready(t):
        return len(votes[t]) >= quorum[t] and "no" not in votes[t].values()

    for i, (op, t, *args) in enumerate(events):
        if op == "draft":
            discarded += len(votes.get(t, {}))
            version[t] += 1
            quorum[t], start[t], votes[t] = args[0], i, {}
            sealed.discard(t)
        elif op == "seal":
            if t in votes and t not in sealed and ready(t):
                sealed.add(t)
                stamps.append((i, t, version[t]))
                waits.append((t, version[t], i-start[t]))
            else:
                failed.append(i)
        elif t in votes and t not in sealed:
            r, = args
            old = votes[t].get(r)
            new = None if op == "undo" else op
            if old != new:
                before = ready(t)
                changes.append((i, t, r, op))
                activity[r] += 1
                if old and new:
                    flips.append(i)
                if new:
                    votes[t][r] = new
                else:
                    del votes[t][r]
                if before != ready(t):
                    (losses if before else gains).append((i, t, version[t]))
        trace.append(sum(ready(k) for k in votes if k not in sealed))
    counts = sorted((t, list(b.values()).count("yes"), list(b.values()).count("no")) for t, b in votes.items())
    ballot = sorted((t, r, v) for t, b in votes.items() for r, v in b.items())
    fastest = min((n for _, _, n in waits), default=0)
    return dict(
        versions=sorted((t, version[t], quorum[t]) for t in votes), counts=counts, votes=ballot,
        ready=sorted(t for t in votes if t not in sealed and ready(t)),
        blocked=[t for t, _, n in counts if n], sealed=sorted(sealed),
        needed=[(t, max(0, quorum[t]-y)) for t, y, _ in counts],
        changes=changes, flips=flips, gains=gains, losses=losses, stamps=stamps,
        failed=failed, waits=waits, fastest=sorted((t, v) for t, v, n in waits if n == fastest),
        discarded=discarded, activity=sorted(activity.items()),
        vetoes=sorted(Counter(r for _, r, v in ballot if v == "no").items()),
        trace=trace, peak=max(trace, default=0),
    )


# Keep the intermediate states of one hand-built history per group, then vary
# identifiers, quantities, ordering and length with a separate deterministic stream.
_SCENARIOS = {
    _roll: [
        ("book", "x", "a", 1), ("add", "z", "a", 5), ("add", "b", "a", 5),
        ("add", "r", "a", 3), ("book", "y", "a", 8), ("lock", "b"), ("book", "k", "a", 6),
        ("book", "i", "a", 4), ("drop", "y"), ("print", "i"), ("drop", "i"),
        ("unlock", "b"), ("book", "v", "a", 9), ("print", "v"), ("add", "c", "h", 9),
        ("book", "w", "h", 3), ("book", "p", "h", 6), ("print", "p"), ("drop", "w"),
    ],
    _ink: [
        ("draw", "c", 1), ("mix", "z", "c", 4, 6), ("mix", "a", "c", 3, 6),
        ("mix", "w", "k", 8, 2), ("draw", "c", 5), ("hold", "z"), ("day", 1),
        ("draw", "c", 4), ("clear", "z"), ("hold", "w"), ("day", 2), ("hold", "z"),
        ("mix", "r", "c", 5, 1), ("draw", "c", 1), ("day", 1),
    ],
    _type: [
        ("break",), ("word", "ink"), ("word", "on"), ("word", "blue"), ("break",),
        ("word", "blue"), ("word", "ink"), ("frame", 4, 2), ("erase", 1),
        ("word", "typesetting"), ("break",), ("break",), ("frame", 20, 4),
        ("erase", 3), ("erase", 99), ("erase", 2), ("break",), ("break",),
    ],
    _press: [
        ("run", 1), ("install", "z", 5), ("install", "a", 5), ("run", 3),
        ("run", 7), ("run", 5), ("stop", "z"), ("stop", "a"), ("run", 3),
        ("fix", 2), ("run", 2), ("run", 1), ("stop", "a"), ("fix", 5),
        ("run", 5), ("run", 4), ("fix", 1), ("stop", "a"),
    ],
    _sheet: [
        ("cut", 1, 1), ("stock", 8, 8), ("stock", 8, 8), ("cut", 3, 4),
        ("cut", 3, 3), ("cut", 4, 8), ("cut", 4, 2), ("cut", 3, 6),
        ("stock", 3, 9), ("cut", 9, 3), ("cut", 1, 5), ("stock", 5, 5),
        ("cut", 5, 5), ("cut", 12, 1),
    ],
    _proof: [
        ("seal", "z"), ("draft", "z", 2), ("yes", "z", "b"), ("yes", "z", "b"),
        ("yes", "z", "a"), ("no", "z", "c"), ("seal", "z"), ("undo", "z", "c"),
        ("no", "z", "a"), ("yes", "z", "a"), ("seal", "z"), ("no", "z", "b"),
        ("seal", "z"), ("draft", "z", 1), ("yes", "z", "b"), ("seal", "z"),
        ("draft", "a", 1), ("yes", "a", "b"), ("seal", "a"), ("draft", "a", 2),
        ("undo", "a", "b"), ("no", "a", "c"),
    ],
}


def _varied(group, seed):
    rng = Random(seed)
    pick = rng.choice
    logs, ids, jobs = [], [], []
    for i in range(10 + 2*seed):
        key = f"p{i}"
        n = rng.randint(1, 9)
        c = pick(["red", "tan"])
        if group == _roll:
            if not ids or rng.random() < 0.29:
                ids.append(key)
                event = "add", key, c, n
            elif not jobs or rng.random() < 0.44:
                jobs.append(key)
                event = "book", key, c, n + rng.randrange(4)
            elif rng.random() < 0.45:
                event = pick(["lock", "unlock"]), pick(ids)
            else:
                event = pick(["print", "drop"]), jobs.pop(rng.randrange(len(jobs)))
        elif group == _ink:
            if not ids or rng.random() < 0.36:
                ids.append(key)
                event = "mix", key, c, n, rng.randint(1, 7)
            else:
                event = pick([("day", rng.randint(1, 3)), ("draw", c, n), ("draw", c, 2),
                              ("hold", pick(ids)), ("clear", pick(ids))])
        elif group == _type:
            event = pick([("frame", n, rng.randint(1, 4)), ("erase", n), ("break",),
                          ("word", "ink"), ("word", "red"), ("word", "a"), ("word", key)])
        elif group == _press:
            if not ids or rng.random() < 0.15:
                ids.append(key)
                event = "install", key, 2*n
            else:
                event = pick([("run", n), ("run", 2), ("stop", pick(ids)), ("fix", n % 3 + 1)])
        elif group == _sheet:
            if rng.random() < 0.36:
                event = "stock", n + 3, rng.randint(3, 14)
            else:
                event = "cut", n, rng.randint(1, 8)
        else:
            title = pick(["label", "cover", "card"])
            voter = pick(["r3", "r1", "r2"])
            event = pick([("draft", title, n % 2 + 1), ("seal", title), ("undo", title, voter),
                          ("yes", title, voter), ("yes", title, voter), ("no", title, voter)])
        logs.append(event)
    return logs


def cases():
    """Yield (report name, fresh event list, expected return value)."""
    for group, scenario in _SCENARIOS.items():
        histories = [scenario[:stop] for stop in range(len(scenario) + 1)]
        histories.extend(_varied(group, seed) for seed in range(1, 15))
        for events in histories:
            for report, answer in group(events).items():
                yield f"{group.__name__[1:]}_{report}", list(events), answer

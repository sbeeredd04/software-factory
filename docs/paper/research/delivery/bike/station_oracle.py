"""Local reference results for the station section of the bike workload."""

from collections import Counter, defaultdict, deque
from random import Random


def rows(items):
    return tuple(sorted(items))


def station_docks(events):
    size = steps = 0
    slots, blocked, bad = {}, set(), []
    for i, (op, *args) in enumerate(events):
        a = args[0]
        if op == "size" and all(p < a for p in set(slots) | blocked):
            size = a
            continue
        if op == "toggle" and a in range(size) and a not in slots:
            blocked.symmetric_difference_update({a})
            continue
        if op == "take" and a in slots.values():
            del slots[next(p for p in slots if slots[p] == a)]
            continue
        if op == "park" and a not in slots.values() and args[1] in range(size):
            free = set(range(size)) - set(slots) - blocked
            if free:
                shift = min((p - args[1]) % size for p in free)
                slots[(args[1] + shift) % size] = a
                steps += shift
                continue
        bad.append(i)
    return rows(slots.items()), rows(blocked), steps, tuple(bad)


def station_returns(events):
    docks, uses, parked, log, bad = {}, Counter(), {}, [], []
    for i, (op, key, *args) in enumerate(events):
        if op == "dock" and key not in docks:
            docks[key] = args[0]
            continue
        if op == "go" and key in parked:
            del parked[key]
            continue
        if op == "back" and key not in parked:
            kind = args[0]
            choices = [
                (t != kind, uses[d], d)
                for d, t in docks.items()
                if t in (kind, "any") and d not in parked.values()
            ]
            if choices:
                d = min(choices)[-1]
                uses[d] += 1
                parked[key] = d
                log.append((key, d))
                continue
        bad.append(i)
    return tuple(log), rows((d, b) for b, d in parked.items()), tuple(bad)


def station_holds(events):
    free, held, claims, bad = set(), {}, [], []
    for i, (op, t, key, *args) in enumerate(events):
        for user, (bike, deadline) in list(held.items()):
            if deadline <= t:
                free.add(bike)
                del held[user]
        if op == "stock" and key not in free and all(b != key for b, _ in held.values()):
            free.add(key)
        elif op == "hold" and key not in held and free:
            bike = min(free)
            free.remove(bike)
            held[key] = bike, t + args[0]
        elif op in ("cancel", "claim") and key in held:
            bike, _ = held.pop(key)
            if op == "cancel":
                free.add(bike)
            else:
                claims.append((key, bike))
        else:
            bad.append(i)
    return rows(free), rows((u, *v) for u, v in held.items()), tuple(claims), tuple(bad)


def station_transfer(events):
    caps, stock, reserved = {}, {}, Counter()
    active, landed, bad = {}, 0, []
    for i, (op, key, *args) in enumerate(events):
        if op == "open" and key not in stock and args[1] <= args[0]:
            caps[key], stock[key] = args
            continue
        if op == "send" and key not in active:
            a, b, n = args
            if a != b and stock.get(a, 0) >= n and b in caps and stock[b] + reserved[b] + n <= caps[b]:
                stock[a] -= n
                reserved[b] += n
                active[key] = a, b, n
                continue
        if op in ("land", "undo") and key in active:
            a, b, n = active[key]
            if op == "land":
                stock[b] += n
                landed += n
            elif stock[a] + reserved[a] + n <= caps[a]:
                stock[a] += n
            else:
                bad.append(i)
                continue
            reserved[b] -= n
            del active[key]
            continue
        bad.append(i)
    return (
        rows((s, stock[s], reserved[s]) for s in stock),
        rows((k, *v) for k, v in active.items()),
        landed,
        tuple(bad),
    )


def station_repair(events):
    work, done, bad = {}, [], []
    for i, (op, *args) in enumerate(events):
        if op == "flag":
            bike, fault, severity = args
            work[bike, fault] = severity
        elif op == "clear" and tuple(args) in work:
            del work[tuple(args)]
        elif op == "next" and work:
            totals = Counter()
            for (bike, _), value in work.items():
                totals[bike] += value
            b, f = min(work, key=lambda pair: (-totals[pair[0]], pair[0], -work[pair], pair[1]))
            done.append((b, f, work.pop((b, f))))
        else:
            bad.append(i)
    return tuple(done), rows((*p, v) for p, v in work.items()), tuple(bad)


def station_balance(events):
    stock = {s: count for s, count, _ in events}
    target = {s: goal for s, _, goal in events}
    moves = []
    while stock:
        gap = {s: target[s] - n for s, n in stock.items()}
        sender = min(gap, key=lambda s: (gap[s], s))
        receiver = min(gap, key=lambda s: (-gap[s], s))
        amount = min(-gap[sender], gap[receiver])
        if amount <= 0:
            break
        moves.append((sender, receiver, amount))
        stock[sender] -= amount
        stock[receiver] += amount
    missing = sum(max(0, target[s] - count) for s, count in stock.items())
    return tuple(moves), rows(stock.items()), missing


def station_queue(events):
    waiting, stock, served, bad = {}, 0, [], []
    for i, (op, key, *args) in enumerate(events):
        if op == "add":
            stock += key
        elif op == "join" and key not in waiting:
            waiting[key] = args[0]
        elif op == "drop" and key in waiting:
            del waiting[key]
        else:
            bad.append(i)
        while waiting:
            head = next(iter(waiting))
            if waiting[head] > stock:
                break
            stock -= waiting.pop(head)
            served.append((i, head))
    return tuple(served), tuple(waiting.items()), stock, tuple(bad)


def station_pressure(events):
    spans = [[], []]
    for (t, n, cap), (end, _, _) in zip(events, events[1:]):
        if n in (0, cap):
            bucket = spans[int(n == cap)]
            if bucket and bucket[-1][1] == t:
                t = bucket.pop()[0]
            bucket.append((t, end))
    totals = [sum(b - a for a, b in bucket) for bucket in spans]
    best = [max(bucket, key=lambda p: p[1] - p[0], default=()) for bucket in spans]
    return *totals, *best


def peak(changes):
    current = high = 0
    first = None
    for t in sorted(changes):
        current += changes[t]
        if current > high:
            high, first = current, t
    return high, first


def station_outages(events):
    merged = []
    for s, a, b in sorted(events):
        if merged and merged[-1][0] == s and merged[-1][2] >= a:
            _, a, end = merged.pop()
            b = max(b, end)
        merged.append((s, a, b))
    changes, lost = Counter(), 0
    for _, a, b in merged:
        changes[a] += 1
        changes[b] -= 1
        lost += b - a
    return tuple(merged), lost, *peak(changes)


def station_access(events):
    paths, log, distance = defaultdict(set), [], 0
    for op, a, b in events:
        if op == "link":
            paths[a].add(b)
        elif op == "shut":
            paths[a].discard(b)
        else:
            queue, seen = deque([(a,)]), {a}
            while queue:
                path = queue.popleft()
                if path[-1] == b:
                    log.append(path)
                    distance += len(path) - 1
                    break
                for nxt in sorted(paths[path[-1]] - seen):
                    seen.add(nxt)
                    queue.append((*path, nxt))
            else:
                log.append(())
    return tuple(log), distance, rows((a, b) for a in paths for b in paths[a])


def station_pools(events):
    stock, links, log = {}, defaultdict(set), []

    def component(start):
        found, work = set(), {start}
        while work:
            node = work.pop()
            found.add(node)
            work |= links[node] - found
        return rows(found), sum(stock[s] for s in found)

    for op, a, *args in events:
        stock.setdefault(a, 0)
        if op == "stock":
            stock[a] = args[0]
        elif op == "pair":
            b = args[0]
            stock.setdefault(b, 0)
            links[a].symmetric_difference_update({b})
            links[b].symmetric_difference_update({a})
        else:
            members, n = component(a)
            log.append((a, len(members), n))
    return tuple(log), rows({component(s) for s in stock})


def station_charge(events):
    queue, log, waste, bad = {}, [], 0, []
    for i, (op, key, *args) in enumerate(events):
        if op == "plug" and key not in queue:
            queue[key] = args[0]
        elif op == "pull" and key in queue:
            del queue[key]
        elif op == "power":
            while key and queue:
                bike = next(iter(queue))
                units = queue.pop(bike) - 1
                key -= 1
                if units:
                    queue[bike] = units
                else:
                    log.append((i, bike))
            waste += key
        else:
            bad.append(i)
    return tuple(log), tuple(queue.items()), waste, tuple(bad)


def station_batteries(events):
    shelf, log, gain, bad = {}, [], 0, []
    for i, (op, key, level, *args) in enumerate(events):
        if key in shelf:
            bad.append(i)
            continue
        if op == "swap":
            ready = [(n, b) for b, n in shelf.items() if n > level and n >= args[0]]
            if not ready:
                bad.append(i)
                continue
            n, battery = min(ready)
            del shelf[battery]
            log.append((key, battery))
            gain += n - level
        shelf[key] = level
    return rows(shelf.items()), tuple(log), gain, tuple(bad)


def station_divert(events):
    sites, spaces, log, total, bad = {}, {}, [], 0, []
    for i, (op, *args) in enumerate(events):
        if op == "site":
            s, x, y, count = args
            sites[s], spaces[s] = (x, y), count
            continue
        x, y, radius = args
        choices = [(abs(a - x) + abs(b - y), s) for s, (a, b) in sites.items() if spaces[s]]
        if not choices or min(choices)[0] > radius:
            bad.append(i)
            continue
        distance, s = min(choices)
        log.append((i, s))
        total += distance
        spaces[s] -= 1
    return tuple(log), total, rows(spaces.items()), tuple(bad)


def station_capacity(events):
    series = defaultdict(lambda: [(-1, 0)])
    for i, (s, delta) in enumerate(events):
        series[s].append((i, series[s][-1][1] + delta))
    result = []
    for s, values in series.items():
        start = -min(n for _, n in values)
        index, maximum = max(values, key=lambda p: p[1])
        result.append((s, start, start + maximum, start + values[-1][1], index))
    return rows(result), sum(r[1] for r in result), sum(r[2] for r in result)


def station_audit(events):
    missed, log = {}, []
    for time, bikes in events:
        seen = set(bikes)
        for b in sorted(set(missed) | seen):
            if b in seen:
                if missed.get(b, 0) >= 2:
                    log.append((time, b, "found"))
                missed[b] = 0
            else:
                missed[b] += 1
                if missed[b] == 2:
                    log.append((time, b, "lost"))
    return (
        tuple(log),
        rows(b for b in missed if missed[b] == 1),
        rows(b for b in missed if missed[b] >= 2),
    )


def station_pairs(events):
    waiting, matched, gaps = {}, [], 0
    for i, (time, a, b) in enumerate(events):
        for j, (prior, x, y) in waiting.items():
            if (x, y) == (b, a) and time - prior <= 30:
                matched.append((j, i))
                gaps += time - prior
                del waiting[j]
                break
        else:
            waiting[i] = time, a, b
    return tuple(matched), tuple(waiting), gaps


def station_clearance(events):
    bookings, bad = {}, []

    def demand():
        changes = Counter()
        for a, b, n in bookings.values():
            changes[a] += n
            changes[b] -= n
        return peak(changes)

    for i, (op, key, *args) in enumerate(events):
        if op == "cancel" and key in bookings:
            del bookings[key]
        elif op == "book" and key not in bookings:
            bookings[key] = args
            if demand()[0] > 5:
                del bookings[key]
                bad.append(i)
        else:
            bad.append(i)
    return rows(bookings), *demand(), tuple(bad)


def station_towing(events):
    parked, log, total, bad = {}, [], 0, []
    for i, (op, t, key, *args) in enumerate(events):
        if op == "pass":
            eligible = rows((when, b) for b, when in parked.items() if t - when >= key)
            for when, b in eligible[: args[0]]:
                total += t - when
                log.append((t, b))
                del parked[b]
        elif (key in parked) == (op == "touch"):
            parked[key] = t
        else:
            bad.append(i)
    return tuple(log), rows(parked.items()), total, tuple(bad)


def station_beacons(events):
    state, log = {}, []
    for time, dock, value in events:
        confirmed, pending = state.get(dock, (0, 0))
        pending = 0 if confirmed == value else pending + 1
        if pending == 3:
            confirmed, pending = value, 0
            log.append((time, dock, confirmed))
        state[dock] = confirmed, pending
    return tuple(log), rows((d, *v) for d, v in state.items())


def station_vans(events):
    free, loads, log, unloaded, bad = {}, {}, [], 0, []
    for i, (op, key, arg) in enumerate(events):
        if op == "van" and key not in free:
            free[key], loads[key] = arg, Counter()
            continue
        if op == "load":
            choices = [(n, v) for v, n in free.items() if n >= arg]
            if choices:
                van = min(choices)[1]
                loads[van][key] += arg
                free[van] -= arg
                log.append((key, arg, van))
                continue
        if op == "visit" and key in loads and arg in loads[key]:
            n = loads[key].pop(arg)
            free[key] += n
            unloaded += n
            continue
        bad.append(i)
    return tuple(log), unloaded, rows((v, free[v], rows(loads[v].items())) for v in free), tuple(bad)


def station_lanes(events):
    assigned, ends, counts, busy, idle = [None] * len(events), [], Counter(), Counter(), 0
    for i in sorted(range(len(events)), key=lambda j: (events[j][0], j)):
        a, b = events[i]
        for lane, end in enumerate(ends):
            if end <= a:
                idle += a - end
                ends[lane] = b
                break
        else:
            lane = len(ends)
            ends.append(b)
        assigned[i] = lane
        counts[lane] += 1
        busy[lane] += b - a
    return tuple(assigned), rows((k, counts[k], busy[k]) for k in counts), idle


def samples(rng, length):
    """Mix boundary examples with independent deterministic command streams."""
    pick, rand = rng.choice, rng.randrange
    names = "abcde"
    a, b, c, d, e = rng.sample(names, 5)

    def stream(*templates):
        # Each field is a population to sample, except "t", the event time.
        t = 0
        for _ in range(length):
            t += rand(4)
            op, *fields = pick(templates)
            yield (op, *(t if field == "t" else pick(field) for field in fields))

    qty, level, small, pos = range(1, 6), range(6), names[:3], range(-1, 7)
    yield (
        station_docks,
        [
            ("size", 4),
            ("toggle", 3),
            ("park", a, 3),
            ("park", b, 0),
            ("size", 2),
            ("toggle", 3),
            ("take", a),
            ("park", c, 1),
            *stream(
                ("size", qty),
                ("park", names, pos),
                ("park", names, pos),
                ("toggle", pos),
                ("take", names),
            ),
        ],
    )
    kinds = ("road", "cargo", "any")
    yield (
        station_returns,
        [
            ("dock", c, "road"),
            ("dock", a, "road"),
            ("dock", b, "any"),
            ("back", d, "road"),
            ("go", d),
            ("back", e, "road"),
            ("back", d, "cargo"),
            *stream(
                ("dock", names, kinds),
                ("back", names, kinds[:2]),
                ("go", names),
                ("back", names, kinds[:2]),
            ),
        ],
    )
    yield (
        station_holds,
        [
            ("stock", 0, b),
            ("stock", 0, a),
            ("hold", 0, c, 1),
            ("hold", 0, d, 2),
            ("stock", 0, a),
            ("claim", 1, c),
            ("claim", 1, d),
            ("hold", 1, e, 3),
            *(
                (op, t + 1, *args)
                for op, t, *args in stream(
                    ("stock", "t", names),
                    ("hold", "t", names, qty),
                    ("claim", "t", names),
                    ("hold", "t", names, qty),
                    ("cancel", "t", names),
                )
            ),
        ],
    )
    yield (
        station_transfer,
        [
            ("open", a, 5, 5),
            ("open", b, 4, 0),
            ("open", c, 6, 4),
            ("send", d, a, b, 3),
            ("send", e, c, a, 2),
            ("undo", d),
            ("send", a, c, b, 2),
            ("land", d),
            ("undo", e),
            *stream(
                ("open", names, qty, level),
                ("send", names, names, names, qty),
                ("send", names, (a, b, c), (a, b, c), (1, 2)),
                ("land", names),
                ("undo", names),
            ),
        ],
    )
    yield (
        station_repair,
        [
            ("flag", a, c, 1),
            ("flag", a, c, 2),
            ("flag", a, d, 2),
            ("flag", b, c, 4),
            ("next",),
            ("next",),
            *stream(
                ("flag", names, small, qty),
                ("flag", names, small, qty),
                ("clear", names, small),
                ("next",),
            ),
        ],
    )
    extra = [(s, rand(10), rand(10)) for s in "fghijklmnop"[: length // 3]]
    yield station_balance, [(a, 8, 3), (b, 5, 0), (c, 2, 6), (d, 0, 4), (e, 1, 1), *extra]
    yield (
        station_queue,
        [
            ("join", a, 5),
            ("join", b, 1),
            ("add", 3),
            ("join", c, 2),
            ("join", b, 2),
            ("drop", a),
            ("join", b, 2),
            *stream(("join", names, qty), ("add", qty), ("drop", names), ("join", names, qty)),
        ],
    )
    pressure = [(0, 0, 3), (1, 0, 2), (4, 1, 1), (6, 2, 2), (8, 1, 2)]
    for _ in range(length):
        capacity = pick(qty)
        pressure.append((pressure[-1][0] + pick(qty), rand(capacity + 1), capacity))
    yield station_pressure, pressure
    outages = [(a, 5, 10), (b, 0, 5), (a, 9, 12), (a, 4, 5), (a, 6, 8)]
    for _ in range(length):
        start = rand(35)
        outages.append((pick(names), start, start + pick(qty)))
    yield station_outages, outages
    yield (
        station_access,
        [
            ("link", a, b),
            ("link", a, c),
            ("link", b, d),
            ("link", c, d),
            ("link", d, a),
            ("route", a, d),
            ("shut", a, b),
            ("route", a, d),
            ("route", a, a),
            ("route", e, d),
            *stream(("link", names, names), ("shut", names, names), ("route", names, names)),
        ],
    )
    yield (
        station_pools,
        [
            ("stock", b, 3),
            ("pair", a, b),
            ("pair", b, c),
            ("ask", c),
            ("pair", b, a),
            ("ask", a),
            *(
                event
                for event in stream(
                    ("pair", names, names),
                    ("stock", names, level),
                    ("ask", names),
                    ("pair", names, names),
                )
                if event[0] != "pair" or event[1] != event[2]
            ),
        ],
    )
    yield (
        station_charge,
        [
            ("power", 2),
            ("plug", c, 2),
            ("plug", a, 1),
            ("plug", b, 4),
            ("power", 4),
            ("pull", a),
            *stream(("plug", names, qty), ("plug", names, qty), ("pull", names), ("power", qty)),
        ],
    )
    yield (
        station_batteries,
        [
            ("store", a, 3),
            ("store", b, 3),
            ("store", c, 4),
            ("swap", d, 2, 3),
            ("swap", e, 3, 2),
            ("swap", d, 1, 2),
            *stream(
                ("store", names, level), ("swap", names, level, level), ("swap", names, level, level)
            ),
        ],
    )
    yield (
        station_divert,
        [
            ("site", b, 0, -1, 1),
            ("site", a, 1, 0, 2),
            ("back", 0, 0, 1),
            ("back", 0, -1, 0),
            ("back", 0, -1, 0),
            *stream(
                ("site", names, pos, pos, level), ("back", pos, pos, level), ("back", pos, pos, level)
            ),
        ],
    )
    yield (
        station_capacity,
        [
            (a, -3),
            (b, 4),
            (b, -4),
            (b, 4),
            (a, 1),
            (c, 0),
            *((pick(names), rand(-5, 6)) for _ in range(length)),
        ],
    )
    yield (
        station_audit,
        [
            (0, (a, b)),
            (1, ()),
            (2, (c,)),
            (3, (b,)),
            (4, (b, a)),
            *((i + 5, tuple(rng.sample(names, rand(6)))) for i in range(length)),
        ],
    )
    trips = [(0, a, b), (0, a, b), (30, b, a), (31, b, a), (31, a, b)]
    for _ in range(length):
        trips.append((trips[-1][0] + rand(10), *rng.sample(small, 2)))
    yield station_pairs, trips
    bookings = [
        ("book", a, 0, 5, 3),
        ("book", b, 5, 8, 5),
        ("book", c, 3, 6, 1),
        ("cancel", b),
        ("book", c, 3, 6, 2),
    ]
    for _ in range(length):
        start, key = rand(10), pick(names)
        bookings.append(
            ("book", key, start, start + pick(qty), rand(1, 7)) if rand(3) else ("cancel", key)
        )
    yield station_clearance, bookings
    yield (
        station_towing,
        [
            ("park", 0, c),
            ("park", 0, a),
            ("park", 0, b),
            ("touch", 1, c),
            ("pass", 2, 2, 1),
            *(
                (op, t + 2, *args)
                for op, t, *args in stream(
                    ("park", "t", names),
                    ("park", "t", names),
                    ("touch", "t", names),
                    ("pass", "t", level, qty),
                )
            ),
        ],
    )
    yield (
        station_beacons,
        [
            (0, a, 1),
            (1, b, 1),
            (2, a, 1),
            (3, a, 1),
            (4, a, 0),
            (5, a, 1),
            (6, a, 0),
            (7, a, 0),
            (8, c, 1),
            (9, a, 0),
            *((i + 10, pick(small), rand(2)) for i in range(length)),
        ],
    )
    yield (
        station_vans,
        [
            ("van", a, 4),
            ("van", b, 4),
            ("van", c, 7),
            ("load", d, 2),
            ("load", d, 1),
            ("load", e, 2),
            ("visit", min(a, b), d),
            *stream(
                ("van", names, qty), ("load", names, qty), ("load", names, qty), ("visit", names, names)
            ),
        ],
    )
    jobs = [(5, 8), (2, 5), (2, 6), (1, 2), (10, 12)]
    for _ in range(length):
        start = rand(22)
        jobs.append((start, start + pick(qty)))
    yield station_lanes, jobs


def cases():
    """Yield lists and exact tuple results, including empty and single-event cases."""
    rng = Random(84207)
    for i in range(26):
        for fn, events in samples(rng, 9 + i):
            if not i:
                for short in ([], events[:1]):
                    yield fn.__name__, short, fn(short)
            yield fn.__name__, events, fn(events)

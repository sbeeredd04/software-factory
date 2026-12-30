"""Deterministic acceptance examples for donations, the ticket queue and membership scans."""

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations, groupby
from random import Random
from statistics import median_low


def _streak(days):
    best = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous == day - 1 else 1
        best = max(best, run)
        previous = day
    return best


def _gifts(rows):
    pairs = Counter()
    donors = Counter()
    funds = Counter()
    gross = Counter()
    highs = Counter()
    opened = {}
    first = {}
    milestones = {}
    days = defaultdict(set)
    supporters = defaultdict(set)
    allowance_used = Counter()
    match = Counter()
    refunds = high = 0
    excess, closed, reopened, lifetimes, records, flow, circle = [], [], [], [], [], [], []

    def date(row):
        return row["day"]

    for day, entries in groupby(sorted(rows, key=date), date):
        start = donors.total()
        for row in entries:
            donor, fund, amount = row["donor"], row["fund"], row["cents"]
            pair = donor, fund
            before = pairs[pair]
            delta = max(-before, amount)
            pairs[pair] += delta
            donors[donor] += delta
            funds[fund] += delta
            highs[pair] = max(highs[pair], pairs[pair])
            if amount > 0:
                if before == 0:
                    if pair in opened:
                        reopened.append((day, donor, fund))
                    opened[pair] = day
                first.setdefault(fund, donor)
                gross[donor] += amount
                days[donor].add(day)
                supporters[day].add(donor)
                key = day, donor
                match[fund] += min(amount, max(0, 500 - allowance_used[key]))
                allowance_used[key] += amount
            else:
                refunds -= delta
                if delta > amount:
                    excess.append((day, donor, fund, delta - amount))
                if before and not pairs[pair]:
                    closed.append((day, donor, fund))
                    lifetimes.append((donor, fund, day - opened[pair]))
            if donors[donor] >= 1000:
                milestones.setdefault(donor, day)
            if donors.total() > high:
                high = donors.total()
                records.append((day, high))
        flow.append((day, donors.total() - start))
        circle.append((day, sum(value >= 1000 for value in donors.values())))

    split, favorite, gaps = [], [], []
    for donor in sorted(donors):
        active = [(fund, balance) for (d, fund), balance in pairs.items() if d == donor and balance]
        if len(active) >= 2:
            split.append((donor, len(active)))
        if active:
            favorite.append((donor, *min(active, key=lambda item: (-item[1], item[0]))))
        dates = sorted(days[donor])
        if len(dates) >= 2:
            gaps.append((donor, max(b - a for a, b in zip(dates, dates[1:]))))

    return {
        "net": donors.total(),
        "refunded": refunds,
        "excess": excess,
        "by_fund": sorted(funds.items()),
        "rank": sorted((+donors).items(), key=lambda x: (-x[1], x[0])),
        "split": split,
        "favorite": favorite,
        "majority": sorted((f, d) for (d, f), v in pairs.items() if 2 * v > funds[f]),
        "closed": closed,
        "reopened": reopened,
        "milestones": sorted(milestones.items()),
        "circle": circle,
        "flow": flow,
        "best_day": max(flow, key=lambda item: item[1])[0] if flow else -1,
        "records": records,
        "frequency": sorted((d, len(days[d])) for d in donors),
        "streak": sorted((d, _streak(days[d])) for d in donors),
        "gaps": gaps,
        "returning": [(d, len(supporters[d] & supporters[d - 1])) for d, _ in flow],
        "match": sorted((f, match[f]) for f in funds),
        "limit": sorted(key for key, v in allowance_used.items() if v >= 500),
        "peak": sorted((d, f, v) for (d, f), v in highs.items()),
        "lifetimes": lifetimes,
        "reversed": sorted((d, gross[d]) for d in gross if not donors[d]),
        "founders": sorted(first.items()),
        "surplus": sorted((day, d, v - 500) for (day, d), v in allowance_used.items() if v > 500),
    }


@dataclass
class _Wait:
    party: str
    size: int
    start: int
    end: int
    boosts: int = 0

    @property
    def duration(self):
        return self.end - self.start


def _line(rows):
    queue = []
    waits = []
    admitted = Counter()
    removed = {}
    served, left, rejoins, ignored, overtakes, periods, promoted = [], [], [], [], [], [], []
    idle, displaced, front, losses = Counter(), Counter(), Counter(), Counter()
    hourly, turnover = Counter(), {}
    peak = crowd = (-1, 0)
    run = best = previous = 0
    final = max((row["minute"] for row in rows), default=0)

    for row in sorted(rows, key=lambda r: r["minute"]):
        minute, op, party = row["minute"], row["op"], row["party"]
        if queue:
            front[queue[0].party] += minute - previous
        previous = minute
        position = next((i for i, w in enumerate(queue) if w.party == party), None)
        success = op == "call" and bool(queue)
        run = run + 1 if success else 0
        best = max(best, run)
        if op == "join" and position is None:
            if not queue:
                start, highest = minute, 0
            if party in removed:
                rejoins.append((minute, party, minute - removed[party]))
            admitted[party] += 1
            wait = _Wait(party, row["size"], minute, final)
            waits.append(wait)
            queue.append(wait)
        elif success or (op == "leave" and position is not None):
            wait = queue.pop(0 if success else position)
            wait.end = minute
            removed[wait.party] = minute
            if success:
                served.append((minute, wait.party, wait.size, wait.duration))
                hourly[minute // 60] += wait.size
                if wait.boosts:
                    promoted.append((minute, wait.party, wait.boosts))
            else:
                left.append((minute, wait.party, wait.duration))
                losses[wait.start] += wait.size
            if not queue:
                periods.append((start, minute, highest))
        elif op == "boost" and position:
            displaced.update(w.party for w in queue[:position])
            overtakes.append((minute, party, position))
            wait = queue.pop(position)
            wait.boosts += 1
            queue.insert(0, wait)
        else:
            ignored.append((minute, op, party))
            if op == "call":
                idle[minute] += 1

        if queue:
            highest = max(highest, len(queue))
        people = sum(w.size for w in queue)
        turnover[minute] = people
        if len(queue) > peak[1]:
            peak = minute, len(queue)
        if people > crowd[1]:
            crowd = minute, people
    if queue:
        periods.append((start, final, highest))

    services = Counter(p for _, p, _, _ in served)
    leaves = Counter(p for _, p, _ in left)
    hours = Counter(t // 60 for t, *_ in served)
    longest = max((w.duration for w in waits), default=0)
    return {
        "waiting": [(w.party, w.size, w.duration) for w in queue],
        "served": served,
        "left": left,
        "longest": [(w.party, w.start, w.duration) for w in waits if w.duration == longest],
        "total": sum(w.duration for w in waits),
        "person_minutes": sum(w.size * w.duration for w in waits),
        "counts": sorted((p, n, services[p], leaves[p]) for p, n in admitted.items()),
        "rejoins": rejoins,
        "ignored": ignored,
        "peak": peak,
        "crowd": crowd,
        "idle": sorted(idle.items()),
        "by_party": sorted((p, sum(w.duration for w in waits if w.party == p)) for p in admitted),
        "median": median_low([d for *_, d in served]) if served else -1,
        "overtakes": overtakes,
        "displaced": sorted(displaced.items()),
        "promoted": promoted,
        "tail": sum(size for _, _, size, duration in served if duration > 10),
        "quick": sum(duration <= 5 for *_, duration in served),
        "hours": sorted((hour, hours[hour], n) for hour, n in hourly.items()),
        "periods": periods,
        "front": sorted((p, front[p]) for p in admitted),
        "unserved": sorted((p, n) for p, n in admitted.items() if not services[p]),
        "runs": best,
        "losses": sorted(losses.items()),
        "turnover": sorted(turnover.items()),
    }


@dataclass
class _Stay:
    card: str
    room: str
    start: int
    end: int

    @property
    def duration(self):
        return self.end - self.start


def _visit(rows):
    current = {}
    occupants = defaultdict(set)
    visits, stays, ignored, moves, exits, repeats, returns, vacated, breaks = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    active, departed, first, last, peaks = {}, {}, {}, {}, {}
    peak = (-1, 0)
    solo, occupied, shared = Counter(), Counter(), Counter()
    hourly = defaultdict(set)
    final = max((r["minute"] for r in rows), default=0)
    previous = 0

    for row in sorted(rows, key=lambda r: r["minute"]):
        minute, card, room, op = (row[k] for k in ("minute", "card", "room", "op"))
        elapsed = minute - previous
        for key, cards in occupants.items():
            if cards:
                occupied[key] += elapsed
            if len(cards) == 1:
                solo[key] += elapsed
            for pair in combinations(sorted(cards), 2):
                shared[pair] += elapsed
        previous = minute

        before = current.get(card)
        matching = before is not None and before.room == room
        if (op == "in" and matching) or (op == "out" and not matching):
            ignored.append((minute, card, room, op))
            continue
        if before:
            before.end = minute
            occupants[before.room].remove(card)
            if not occupants[before.room]:
                vacated.append((minute, before.room))
        if op == "out":
            del current[card]
            start, _ = active.pop(card)
            exits.append((minute, card, minute - start))
            departed[card] = minute
            continue

        if before:
            moves.append((minute, card, before.room, room))
        else:
            if card in departed:
                breaks.append((minute, card, minute - departed[card]))
            active[card] = minute, []
            visits.append((card, *active[card]))
            hourly[minute // 60].add(card)

        route = active[card][1]
        if room in route:
            repeats.append((minute, card, room))
        if len(route) >= 2 and route[-2] == room:
            returns.append((minute, card, room))
        route.append(room)
        first.setdefault(card, (room, minute))
        last[room] = card, minute
        current[card] = _Stay(card, room, minute, final)
        stays.append(current[card])
        occupants[room].add(card)
        count = len(occupants[room])
        if count > peaks.get(room, (0, 0))[0]:
            peaks[room] = count, minute
        if len(current) > peak[1]:
            peak = minute, len(current)

    times = defaultdict(Counter)
    dwell = Counter()
    counts = Counter()
    members = defaultdict(set)
    for stay in stays:
        times[stay.card][stay.room] += stay.duration
        dwell[stay.room] += stay.duration
        counts[stay.room] += 1
        members[stay.room].add(stay.card)
    longest = max((s.duration for s in stays), default=0)
    edges = Counter((a, b) for _, _, a, b in moves)
    starts = Counter(c for c, _, _ in visits)
    return {
        "inside": sorted((c, s.room, s.duration) for c, s in current.items()),
        "ignored": ignored,
        "moves": moves,
        "exits": exits,
        "entries": sorted((r, n, len(members[r])) for r, n in counts.items()),
        "dwell": sorted(dwell.items()),
        "favorite": sorted((c, max(sorted(t), key=t.get)) for c, t in times.items()),
        "minutes": sorted((c, t.total()) for c, t in times.items()),
        "longest": [(s.card, s.room, s.start, s.duration) for s in stays if s.duration == longest],
        "reach": sorted((c, len(t)) for c, t in times.items()),
        "repeats": repeats,
        "routes": [(c, t, tuple(path)) for c, t, path in visits],
        "links": sorted((*pair, n) for pair, n in edges.items()),
        "returns": returns,
        "peak": peak,
        "room_peaks": sorted((r, *p) for r, p in peaks.items()),
        "vacated": vacated,
        "solo": sorted((r, solo[r]) for r in counts),
        "open": sorted((r, occupied[r]) for r in counts),
        "together": sorted((*pair, n) for pair, n in shared.items() if n),
        "regulars": sorted((c, n) for c, n in starts.items() if n >= 2),
        "breaks": breaks,
        "hours": sorted((h, len(cards)) for h, cards in hourly.items()),
        "last": sorted((r, *entry) for r, entry in last.items()),
        "first": sorted((c, *entry) for c, entry in first.items()),
        "spread": [(c, t, len(set(path))) for c, t, path in visits if len(set(path)) >= 3],
    }


def _donations(rng):
    yield []
    yield [(0, "a", "x", -50)]
    yield [(4, "a", "y", 500)]
    yield [(2, "a", "x", 1000), (2, "a", "x", -1000)]
    yield [(3, "a", "x", -1), (3, "a", "x", 1)]
    yield [(4, "b", "y", 500), (4, "a", "y", 500), (4, "b", "x", 500), (4, "a", "x", 500)]
    yield [
        (6, "b", "x", -1200),
        (1, "b", "x", 1000),
        (5, "b", "x", -200),
        (6, "b", "x", 150),
        (6, "b", "x", -150),
        (9, "b", "x", 1),
    ]
    yield [(4, "b", "x", 500), (4, "b", "y", -200), (4, "a", "x", -300)]
    yield [
        (5, "a", "y", 100),
        (4, "a", "x", 10),
        (3, "a", "x", 30),
        (5, "a", "x", 450),
        (4, "b", "y", 500),
        (5, "b", "x", 150),
        (8, "a", "x", 10),
        (14, "a", "x", 20),
    ]
    yield [
        (1, "b", "x", 300),
        (1, "b", "x", -200),
        (1, "b", "y", 400),
        (2, "b", "x", 501),
        (2, "b", "x", -2),
    ]
    yield [
        (2, "a", "y", -50),
        (0, "b", "x", 999),
        (2, "b", "x", 1),
        (2, "b", "x", -1),
        (6, "a", "y", 999),
    ]
    yield [
        (1, "z", "x", 250),
        (1, "b", "y", 300),
        (1, "z", "y", 15),
        (2, "z", "y", -15),
        (2, "b", "y", -400),
        (3, "z", "x", -251),
        (4, "b", "y", 10),
        (5, "b", "y", -10),
        (6, "a", "x", -1),
    ]
    yield [
        (2, "a", "x", 1),
        (1, "a", "x", -1),
        (0, "a", "x", 1),
        (3, "a", "x", -1),
        (5, "a", "x", 1),
        (5, "a", "x", 1),
    ]
    for length in (11, 19, 31, 50, 65, 90, 120):
        yield [
            (
                rng.randrange(9),
                rng.choice(("m2", "m11", "A")),
                rng.choice(("Z", "y", "q")),
                rng.choice((-1001, -50, -499, 1, 99, 499, 500, 501, 1000)),
            )
            for _ in range(length)
        ]


def _queue(rng):
    def join(t, party="a", size=1):
        return t, "join", party, size

    def boost(t, party="a"):
        return t, "boost", party, 0

    def leave(t, party="a"):
        return t, "leave", party, 0

    def call(t):
        return t, "call", "", 0

    yield []
    yield [call(0), call(0), call(2)]
    yield [join(0)]
    yield [leave(1), boost(2), leave(3, "q")]
    yield [join(1), join(1, "a", 9), boost(1), call(1), join(1), leave(1)]
    yield [leave(10), join(1, "a", 3), join(10, "a", 7), call(21)]
    yield [
        join(0, "c", 5),
        join(2, "b"),
        join(3),
        boost(4),
        boost(7, "b"),
        boost(8),
        call(9),
        call(12),
        call(15),
    ]
    yield [
        join(0, "c"),
        join(1, "b"),
        boost(2, "b"),
        boost(2, "b"),
        join(3),
        leave(4, "c"),
        boost(5),
        leave(11, "q"),
    ]
    yield [
        join(50),
        join(50, "b", 2),
        join(50, "c", 4),
        call(55),
        call(60),
        boost(60, "c"),
        call(61),
        call(62),
    ]
    yield [
        join(9, "z"),
        join(9, "y"),
        join(9, "a"),
        leave(13, "y"),
        leave(13, "a"),
        call(13),
        join(13, "z", 8),
        call(17),
    ]
    yield [join(0), call(4), join(4), call(4), join(4), call(11), join(12), boost(20)]
    yield [
        join(0, "b", 7),
        join(1),
        join(3, "y"),
        boost(4, "y"),
        leave(7, "b"),
        join(8, "b", 5),
        call(9),
        join(10, "y"),
        leave(17),
    ]
    for length in (9, 17, 25, 32, 49, 63, 78, 103):
        rows = []
        for _ in range(length):
            t = rng.randrange(150)
            party = rng.choice(("p10", "p2", "C", "w"))
            rows.append(
                rng.choice(
                    (
                        join(t, party, rng.randint(1, 8)),
                        join(t, party),
                        boost(t, party),
                        leave(t, party),
                        call(t),
                    )
                )
            )
        yield rows


def _scans(rng):
    def enter(t, card="a", room="x"):
        return t, card, room, "in"

    def exit_room(t, card="a", room="x"):
        return t, card, room, "out"

    yield []
    yield [exit_room(5)]
    yield [enter(0)]
    yield [enter(3), enter(7), exit_room(8, "a", "y"), exit_room(10, "q")]
    yield [exit_room(4), enter(0), enter(4), exit_room(4), enter(4)]
    yield [enter(0, "z"), enter(0), enter(0, "b"), exit_room(0), exit_room(0, "z")]
    yield [
        enter(1),
        enter(3, "a", "y"),
        enter(4),
        enter(9, "a", "y"),
        enter(11, "a", "z"),
        enter(14),
        exit_room(15),
    ]
    yield [
        enter(0, "b"),
        enter(2),
        enter(5, "c"),
        exit_room(8, "b"),
        enter(10, "b"),
        enter(11, "a", "y"),
        enter(13, "b", "y"),
        exit_room(16, "c"),
    ]
    yield [
        enter(30, "a", "y"),
        enter(40),
        exit_room(50),
        enter(59),
        exit_room(60),
        enter(60, "a", "z"),
        enter(60, "a", "x"),
        enter(60, "a", "y"),
    ]
    yield [
        enter(1, "a", "z"),
        enter(3),
        enter(5, "a", "y"),
        enter(6, "a", "z"),
        enter(7, "a", "y"),
        exit_room(9, "b"),
    ]
    yield [
        enter(1, "b", "z"),
        enter(3, "b"),
        enter(5, "a", "z"),
        exit_room(7, "b"),
        enter(7, "b", "z"),
        exit_room(7, "a", "z"),
        enter(9, "a", "z"),
        enter(12, "b"),
    ]
    yield [
        enter(60, "b"),
        enter(5),
        enter(5, "b"),
        exit_room(8, "b"),
        enter(59, "b", "y"),
        enter(60),
        exit_room(123),
    ]
    for length in (6, 15, 19, 33, 51, 66, 92, 107):
        yield [
            (
                rng.randrange(185),
                rng.choice(("n2", "n11", "C")),
                rng.choice(("Box", "Arc", "a")),
                rng.choice(("in", "in", "out")),
            )
            for _ in range(length)
        ]


def cases():
    groups = (
        ("gifts", ("day", "donor", "fund", "cents"), _donations(Random(352)), _gifts),
        ("line", ("minute", "op", "party", "size"), _queue(Random(771)), _line),
        ("visit", ("minute", "card", "room", "op"), _scans(Random(843)), _visit),
    )
    for prefix, fields, samples, reference in groups:
        for sample in samples:
            rows = [dict(zip(fields, row, strict=True)) for row in sample]
            for name, expected in reference(rows).items():
                yield f"{prefix}_{name}", deepcopy(rows), expected

"""Deterministic fabric mill replay cases. Keep outside the participant workspace."""

from copy import deepcopy
from itertools import groupby
from random import Random


def winner(scores):
    high = max(scores.values(), default=0)
    return min((k for k, v in scores.items() if v == high > 0), default=None)


def yarn(events):
    shades = sorted({e[1] for e in events})
    lots = {s: [] for s in shades}
    stock, used, waste, short, peak, dry = (dict.fromkeys(shades, 0) for _ in range(6))
    moves, empty, misses, trace = [], [], [], []
    excess = split = age = 0
    for i, (op, shade, units) in enumerate(events):
        queue = lots[shade]
        if op == "put":
            queue.append([i, units])
            stock[shade] += units
            peak[shade] = max(peak[shade], stock[shade])
        else:
            before = len(moves)
            side = 0 if op == "take" else -1
            while queue and units:
                lot, left = queue[side]
                amount = min(left, units)
                moves.append([i, lot, amount])
                stock[shade] -= amount
                units -= amount
                if op == "take":
                    used[shade] += amount
                    age += amount * (i - lot)
                else:
                    waste[shade] += amount
                queue[side][1] -= amount
                if left == amount:
                    empty.append(queue.pop(side)[0])
            split += len(moves) - before >= 2
            dry[shade] += len(moves) > before and not queue
            if units:
                misses.append(i)
                if op == "take":
                    short[shade] += units
                else:
                    excess += units
        trace.append(sum(stock.values()))
    rows = [[s, i, n] for s in shades for i, n in lots[s]]
    return dict(stock=stock, used=used, waste=waste, short=short, excess=excess,
                lots=rows, moves=moves, empty=empty, misses=misses, split=split,
                peak=peak, high=max(trace, default=0), trace=trace, dry=dry,
                oldest=min((i for _, i, _ in rows), default=None), leader=winner(used),
                partial=sorted(i for _, i, n in rows if n < events[i][2]), age=age)


def loom(events):
    ids = sorted({e[1] for e in events})
    state = dict.fromkeys(ids, "idle")
    durations = {s: dict.fromkeys(ids, 0) for s in ("running", "idle", "blocked")}
    starts, jams, longest = (dict.fromkeys(ids, 0) for _ in range(3))
    first = dict.fromkeys(ids)
    rejects, abort, trace, runs = [], [], [], []
    active = {}
    time = resumes = peak = busy = parallel = 0
    transitions = {
        ("idle", "start"): "running", ("running", "jam"): "blocked",
        ("blocked", "fix"): "running", ("running", "stop"): "idle",
        ("blocked", "stop"): "idle",
    }
    for i, (t, key, op) in enumerate(events):
        delta = t - time
        time = t
        for k in ids:
            durations[state[k]][k] += delta
        count = list(state.values()).count("running")
        if delta:
            peak = max(peak, count)
            busy += delta * (count > 0)
            parallel += delta * (count > 1)
        old = state[key]
        new = transitions.get((old, op))
        if new is None:
            rejects.append(i)
        else:
            if old == "running":
                active[key][2] = t
            if new == "running":
                active[key] = [key, t, events[-1][0]]
                runs.append(active[key])
            if op == "start" and first[key] is None:
                first[key] = t
            starts[key] += op == "start"
            jams[key] += op == "jam"
            resumes += op == "fix"
            if old == "blocked" and op == "stop":
                abort.append(i)
            state[key] = new
        trace.append(list(state.values()).count("running"))
    for k, a, b in runs:
        longest[k] = max(longest[k], b - a)
    return dict(state=state, work=durations["running"], loss=durations["blocked"],
                rest=durations["idle"], starts=starts, jams=jams, resumes=resumes,
                rejects=rejects, runs=sorted(runs), longest=longest, first=first,
                open=[k for k in ids if state[k] != "idle"], abort=abort, peak=peak,
                busy=busy, parallel=parallel, best=winner(durations["running"]), trace=trace)


def roll(events):
    ids = sorted({e[0] for e in events})
    cloth = {k: [0] * max(e[2] for e in events if e[0] == k) for k in ids}
    fixed, raised, score, peak, cleanest, count = (dict.fromkeys(ids, 0) for _ in range(6))
    repeat, trace, bands, faults = [], [], [], []
    first = dict.fromkeys(ids)
    for i, (k, a, b, grade) in enumerate(events):
        old = cloth[k][a:b]
        if all(g == grade for g in old):
            repeat.append(i)
        fixed[k] += sum(g > 0 and grade == 0 for g in old)
        raised[k] += sum(g < grade for g in old)
        cloth[k][a:b] = [grade] * (b - a)
        score[k] = sum(cloth[k])
        peak[k] = max(peak[k], score[k])
        trace.append(sum(score.values()))
    for k, metres in cloth.items():
        start = 0
        for grade, group in groupby(metres):
            end = start + len(list(group))
            bands.append([k, start, end, grade])
            if not grade:
                cleanest[k] = max(cleanest[k], end - start)
            start = end
        start = 0
        for faulty, group in groupby(metres, bool):
            end = start + len(list(group))
            if faulty:
                if first[k] is None:
                    first[k] = start
                faults.append([k, start, end])
                count[k] += 1
            start = end
    clear, minor, major = ({k: cloth[k].count(g) for k in ids} for g in range(3))
    return dict(length={k: len(cloth[k]) for k in ids}, clear=clear, minor=minor,
                major=major, score=score, bands=bands, faults=faults, count=count,
                cleanest=cleanest, widest=max((b - a for _, a, b in faults), default=0),
                first=first, good=[k for k in ids if not score[k]], worst=winner(score),
                fixed=fixed, raised=raised, repeat=repeat, trace=trace, peak=peak)


def dye(events):
    ids = sorted({e[1] for e in events if e[1]})
    left, work, lost, rank, wait = (dict.fromkeys(ids, 0) for _ in range(5))
    first, end = dict.fromkeys(ids), dict.fromkeys(ids)
    booked, elapsed = {}, {}
    done, void, rejects, trace, spans = [], [], [], [], []
    clock = idle = peak = switches = 0

    def queue():
        return sorted((k for k in ids if left[k]), key=lambda k: (-rank[k], booked[k][0]))

    for i, (op, key, n) in enumerate(events):
        if op == "run":
            for _ in range(n):
                pending = queue()
                if not pending:
                    idle += 1
                else:
                    k = pending[0]
                    for other in pending[1:]:
                        wait[other] += 1
                    if first[k] is None:
                        first[k] = clock
                    work[k] += 1
                    left[k] -= 1
                    adjacent = bool(spans and spans[-1][2] == clock)
                    if adjacent and spans[-1][0] == k:
                        spans[-1][2] += 1
                    else:
                        switches += adjacent
                        spans.append([k, clock, clock + 1])
                    if not left[k]:
                        done.append(k)
                        end[k] = clock + 1
                        elapsed[k] = end[k] - booked[k][1]
                clock += 1
        elif op == "book" and key not in booked:
            booked[key] = (i, clock)
            left[key] = n
        elif op == "boost" and left[key]:
            rank[key] += n
        elif op == "cancel" and left[key]:
            void.append(key)
            lost[key], left[key] = left[key], 0
        else:
            rejects.append(i)
        trace.append(sum(left.values()))
        peak = max(peak, len(queue()))
    return dict(clock=clock, left=left, work=work, lost=lost, rank=rank, queue=queue(),
                first=first, end=end, done=done, void=void, rejects=rejects, idle=idle,
                trace=trace, peak=peak, spans=spans, switches=switches, wait=wait,
                slowest=winner(elapsed))


def samples(replay):
    yield []
    examples = {
        yarn: [
            [["take", "red", 1], ["spoil", "tan", 4]],
            [["put", "z", 2], ["put", "a", 3], ["take", "a", 2], ["take", "z", 2]],
            [["put", "x", 2], ["put", "x", 4], ["put", "x", 3],
             ["spoil", "x", 5], ["take", "x", 6], ["put", "x", 2]],
        ],
        loom: [
            [[4, "L", "fix"], [9, "L", "start"]],
            [[0, "z", "start"], [0, "a", "start"], [3, "z", "stop"], [3, "a", "stop"]],
            [[0, "x", "start"], [1, "x", "jam"], [1, "x", "fix"], [1, "x", "jam"],
             [2, "x", "stop"], [2, "y", "start"], [4, "y", "jam"], [8, "x", "fix"]],
        ],
        roll: [
            [["b", 2, 500, 0]],
            [["z", 0, 2, 1], ["a", 1, 2, 2]],
            [["x", 1, 8, 2], ["x", 2, 7, 1], ["x", 3, 6, 0],
             ["x", 1, 3, 0], ["x", 0, 3, 0], ["x", 7, 10, 1]],
        ],
        dye: [
            [["cancel", "x", 3], ["run", "", 2], ["boost", "y", 5]],
            [["book", "z", 2], ["run", "", 3], ["book", "a", 2], ["run", "", 2]],
            [["book", "z", 4], ["book", "a", 2], ["run", "", 1], ["run", "", 1],
             ["boost", "a", 2], ["run", "", 1], ["cancel", "a", 1],
             ["book", "a", 1], ["run", "", 2], ["book", "z", 3]],
        ],
    }
    yield from examples[replay]
    rng = Random(137)
    for size in range(1, 18):
        stream = []
        time = 0
        for _ in range(size * 3):
            key = rng.choice(["Z", "A", "K", "B", "C"][:1 + size % 5])
            n = rng.randint(1, 9)
            if replay is yarn:
                stream.append([rng.choice(["put", "put", "take", "spoil"]), key, n])
            elif replay is loom:
                time += rng.randrange(4)
                stream.append([time, key, rng.choice(["start", "jam", "fix", "stop"])])
            elif replay is roll:
                a = rng.randrange(20)
                stream.append([key, a, a + n, rng.randrange(3)])
            else:
                op = rng.choice(["book", "book", "boost", "cancel", "run", "run"])
                stream.append([op, "" if op == "run" else key, n])
        yield stream


def cases():
    for replay in (yarn, loom, roll, dye):
        for events in samples(replay):
            for suffix, expected in replay(events).items():
                yield f"{replay.__name__}_{suffix}", deepcopy(events), expected

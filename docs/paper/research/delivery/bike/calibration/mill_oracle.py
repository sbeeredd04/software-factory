"""Deterministic reference replays for the appliance service desk."""

from random import Random


def rows(mapping):
    return tuple(sorted(mapping.items()))


def loaners(events):
    line, rejected = [], []
    loans = 0
    for i, (op, key) in enumerate(events):
        if op == "ask" and key not in line:
            loans += len(line) < 2
            line.append(key)
        elif op == "leave" and key in line:
            loans += line.index(key) < 2 and len(line) > 2
            line.remove(key)
        else:
            rejected.append(i)
    return loans, tuple(sorted(line[:2])), tuple(line[2:]), tuple(rejected)


def warranties(events):
    plans, short = {}, []
    paid = 0
    for i, (day, op, key, n) in enumerate(events):
        if op == "buy":
            plans[key] = day + n - 1, 100
            continue
        last, left = plans.get(key, (-1, 0))
        grant = min(n, left) if day <= last else 0
        if grant:
            plans[key] = last, left - grant
        paid += grant
        if grant < n:
            short.append((i, n - grant))
    state = tuple((k, *plans[k]) for k in sorted(plans))
    return paid, sum(n for _, n in short), state, tuple(short)


def bins(events):
    counts, left = {}, []
    moved = 0
    for i, (op, src, dst, n) in enumerate(events):
        amount = min(n, 10 - counts.get(dst, 0))
        if op == "move":
            amount = min(amount, counts.get(src, 0)) if src != dst else 0
            counts[src] = counts.get(src, 0) - amount
            moved += amount
        counts[dst] = counts.get(dst, 0) + amount
        if amount < n:
            left.append((i, n - amount))
    return moved, rows({k: v for k, v in counts.items() if v}), tuple(left)


def visits(events):
    book, rejected = {}, []
    for i, (op, key, start, duration) in enumerate(events):
        end = start + duration
        if op == "cancel":
            if book.pop(key, None) is None:
                rejected.append(i)
        elif any(k != key and a < end and b > start for k, (a, b) in book.items()):
            rejected.append(i)
        else:
            book[key] = start, end
    state = tuple(sorted((a, b, k) for k, (a, b) in book.items()))
    return sum(b - a for a, b, k in state), state, tuple(rejected)


def filters(events):
    batches, short = [], []
    cost = 0
    for i, (op, n, price) in enumerate(events):
        if op == "receive":
            batches.append((n, price))
            continue
        while n and batches:
            count, unit = batches.pop(0)
            take = min(count, n)
            cost += unit * take
            n -= take
            if take < count:
                batches.insert(0, (count - take, unit))
        if n:
            short.append((i, n))
    return cost, tuple(batches), tuple(short)


def meters(events):
    state, rejected = {}, []
    wraps = total = 0
    for i, (key, reading) in enumerate(events):
        prev, running = state.get(key, (reading, 0))
        diff = (reading - prev) % 100
        if diff > 50:
            rejected.append(i)
            continue
        wraps += prev > reading
        total += diff
        state[key] = reading, running + diff
    return total, wraps, tuple((k, *state[k]) for k in sorted(state)), tuple(rejected)


def dispatch(events):
    pending, served, rejected = {}, [], []
    for i, (op, key, priority) in enumerate(events):
        if op == "open":
            opened = pending.get(key, (0, i))[1]
            pending[key] = priority, opened
        elif pending:
            first = min(pending, key=lambda k: (-pending[k][0], pending[k][1]))
            served.append(first)
            del pending[first]
        else:
            rejected.append(i)
    state = tuple((k, *pending[k]) for k in sorted(pending))
    return tuple(served), state, tuple(rejected)


def diagnostics(events):
    state, changes = {}, []
    for i, (key, result) in enumerate(events):
        locked, prev, streak = state.get(key, (False, "", 0))
        streak = streak + 1 if prev == result else 1
        if (locked and result == "pass" and streak == 2) or (
            not locked and result == "fail" and streak == 3
        ):
            locked = not locked
            changes.append((i, locked))
        state[key] = locked, result, streak
    final = tuple((k, *state[k]) for k in sorted(state))
    return sum(lock for _, lock in changes), final, tuple(changes)


def tools(events):
    van, evicted = [], []
    hits = loads = 0
    for i, (op, key) in enumerate(events):
        present = key in van
        if present:
            van.remove(key)
        if op == "use":
            hits += present
            loads += not present
            if len(van) == 3:
                evicted.append((i, van.pop(0)))
            van.append(key)
    return hits, loads, tuple(van), tuple(evicted)


def deposits(events):
    stacks, rejected = {}, []
    refunded = 0
    for i, (op, key, n) in enumerate(events):
        stack = stacks.setdefault(key, [])
        if op == "pay":
            stack.append(n)
        elif sum(stack) < n:
            rejected.append(i)
        else:
            refunded += n
            while n > 0:
                n -= stack.pop()
            if n < 0:
                stack.append(-n)
    return refunded, rows({k: tuple(v) for k, v in stacks.items() if v}), tuple(rejected)


def pickups(events):
    holds, expired, rejected = {}, [], []
    collected = 0
    for i, (day, op, key, n) in enumerate(events):
        for due, k in sorted((d, k) for k, d in holds.items() if d <= day):
            del holds[k]
            expired.append((i, k))
        if op == "hold":
            holds[key] = holds.get(key, day) + n
        elif key in holds:
            collected += 1
            del holds[key]
        else:
            rejected.append(i)
    return collected, rows(holds), tuple(expired), tuple(rejected)


def benches(events):
    free, assigned, rejected = [0, 0], [], []
    waits = 0
    for i, (arrival, duration) in enumerate(events):
        start, bench = min((max(arrival, time), b) for b, time in enumerate(free))
        if start - arrival > 5:
            rejected.append(i)
        else:
            waits += start - arrival
            free[bench] = start + duration
            assigned.append((i, bench, start))
    return waits, tuple(free), tuple(assigned), tuple(rejected)


# Each trace targets a boundary that might be rare in the generated logs.
TRACES = {
    loaners: [("ask", k) for k in "dbaca"] + [("leave", "d"), ("leave", "c")],
    warranties: [(1, "buy", "a", 2), (2, "claim", "a", 80),
                 (2, "claim", "a", 30), (3, "claim", "a", 1)],
    bins: [("stock", "a", "a", 8), ("move", "a", "a", 2),
           ("stock", "a", "b", 6), ("move", "a", "b", 9)],
    visits: [("book", "b", 0, 5), ("book", "a", 5, 2),
             ("book", "a", 4, 3), ("book", "b", 1, 4)],
    filters: [("receive", 2, 3), ("receive", 2, 3), ("receive", 1, 9),
              ("fit", 3, 8), ("fit", 3, 7)],
    meters: [("a", n) for n in (99, 49, 0, 49, 50)],
    dispatch: [("open", "z", 1), ("open", "a", 2), ("open", "z", 2),
               ("serve", "x", 1), ("open", "z", 3)],
    diagnostics: [("a", "fail")] * 4 + [("b", "pass")] + [("a", "pass")] * 3,
    tools: [("use", k) for k in "abcad"] + [("wash", "a")],
    deposits: [("pay", "a", 5), ("pay", "a", 2), ("refund", "a", 8),
               ("refund", "a", 4)],
    pickups: [(0, "hold", "z", 2), (0, "hold", "a", 3),
              (1, "hold", "z", 1), (3, "collect", "z", 1)],
    benches: [(0, 5), (0, 6), (0, 5), (0, 1), (10, 1)],
}


def cases():
    for number, (replay, trace) in enumerate(TRACES.items()):
        rng = Random(3100 + number)
        pick = rng.choice
        logs = [trace[:i] for i in range(len(trace) + 1)]
        for length in range(8, 56, 2):
            day, events = 0, []
            for _ in range(length):
                day += pick([0, 0, 1, 2])
                key = pick("zdacb")
                n, price = rng.randint(1, 12), rng.randint(1, 5)
                events.append({
                    loaners: (pick(["ask", "ask", "leave"]), key),
                    warranties: (day, pick(["buy", "claim", "claim"]), key, n * 10 if n > 6 else n),
                    bins: (pick(["stock", "move", "move"]), key, pick("zdacb"), n),
                    visits: (pick(["book", "book", "cancel"]), key, rng.randrange(24), n),
                    filters: (pick(["receive", "fit"]), n, price),
                    meters: (key, rng.randrange(100)),
                    dispatch: (pick(["open", "open", "serve"]), key, price),
                    diagnostics: (key, pick(["fail", "fail", "pass"])),
                    tools: (pick(["use", "use", "use", "wash"]), key),
                    deposits: (pick(["pay", "refund"]), key, n),
                    pickups: (day, pick(["hold", "hold", "collect"]), key, n),
                    benches: (day, n),
                }[replay])
            logs.append(events)
        for events in logs:
            yield replay.__name__, events, replay(events)

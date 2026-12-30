"""Small exact scheduling instances and an exhaustive reference evaluator."""

from fractions import Fraction
from itertools import combinations, permutations


def fixtures():
    return [
        [],
        [(0, 1, 1, 1)],
        [(11, 4, 12, 9)],
        [(7, 3, 12, 5)],
        [(1, 3, 4, 5)] * 2,
        [(2, 2, 9, 3)] * 3,
        [(4, 2, 6, 4), (0, 4, 4, 8), (2, 1, 8, 2)],
        [(0, 4, 9, 8), (1, 1, 2, 9), (2, 2, 4, 1)],
        [(9, 3, 12, 1), (3, 2, 5, 8), (0, 1, 1, 4)],
        [(1, 3, 9, 6), (0, 3, 8, 5), (2, 1, 3, 6), (0, 2, 7, 3)],
        [(0, 4, 4, 6), (0, 2, 2, 3), (2, 2, 4, 3), (5, 1, 8, 1)],
        [(0, 2, 4, 1), (0, 3, 7, 2), (0, 1, 5, 7), (0, 2, 2, 8)],
        [(5, 4, 6, 9), (2, 2, 8, 2), (1, 4, 9, 5), (0, 1, 5, 9)],
        [(3, 1, 7, 1), (1, 2, 6, 2), (1, 3, 5, 5), (2, 1, 6, 9), (9, 2, 12, 5)],
        [(0, 4, 10, 7), (2, 2, 4, 6), (2, 2, 7, 5), (1, 1, 3, 1), (0, 1, 3, 3)],
        [(0, 1, 12, 1), (1, 1, 6, 2), (2, 2, 7, 4), (0, 2, 9, 2), (6, 2, 12, 8), (1, 1, 5, 3)],
        [(0, 4, 4, 9)] * 6,
        [(1, 4, 6, 4), (3, 2, 5, 2), (2, 4, 9, 4), (3, 1, 4, 3), (0, 3, 5, 4), (6, 3, 12, 8)],
    ]


def reference(rows):
    ids = range(len(rows))
    r, p, d, w = ([row[k] for row in rows] for k in range(4))
    fifo = sorted(ids, key=r.__getitem__)
    slots = range(12)
    out = {}

    def run(order, mode=None, block=None):
        t = 0
        finishes = []
        for i in order:
            t = max(t, r[i])
            if mode == "day" and t % 4 + p[i] > 4:
                t += 4 - t % 4
            if mode == "batch":
                t += -t % 3
            if block is not None and t <= block < t + p[i]:
                t = block + 1
            t += p[i]
            finishes.append(t)
            if mode == "break":
                t += 1
        return finishes

    def valid(order, **kwargs):
        return all(f <= d[i] for i, f in zip(order, run(order, **kwargs)))

    def dispatch(key):
        waiting = set(ids)
        t = 0
        order = []
        while waiting:
            t = max(t, min(r[i] for i in waiting))
            i = min((i for i in waiting if r[i] <= t), key=lambda i: (key(i), i))
            order.append(i)
            waiting.remove(i)
            t += p[i]
        return order

    out["work"] = sum(p)
    end = dict(zip(fifo, run(fifo)))
    out["fifo_finish"] = [end[i] for i in ids]
    out["fifo_wait"] = sum((end[i] - p[i] - r[i]) * w[i] for i in ids)
    out["fifo_late"] = [i for i in fifo if end[i] > d[i]]
    idle, accepted, busy = [], [], []
    prev = t = 0
    for i in fifo:
        start = end[i] - p[i]
        if prev < start:
            idle.append((prev, start))
        busy.extend(range(start, end[i]))
        prev = end[i]
        if max(t, r[i]) + p[i] <= d[i]:
            accepted.append(i)
            t = max(t, r[i]) + p[i]
    out["days"] = [sum(t // 4 == day for t in busy) for day in range((prev + 3) // 4)]
    out["fifo_idle"] = idle
    out["accept"] = accepted
    out["slack"] = [d[i] - r[i] - p[i] for i in ids]
    out["impossible"] = [i for i in ids if out["slack"][i] < 0]
    out["shortest"] = dispatch(p.__getitem__)
    out["urgent"] = run(dispatch(d.__getitem__))
    order = dispatch(lambda i: -Fraction(w[i], p[i]))
    out["density"] = sum(w[i] for i, f in zip(order, run(order)) if f <= d[i])
    order = dispatch(lambda i: d[i] - p[i])
    out["critical"] = max([0] + [f - d[i] for i, f in zip(order, run(order))])
    out["pair_conflicts"] = sum(
        not valid((i, j)) and not valid((j, i)) for i, j in combinations(ids, 2)
    )
    out["forced"] = [(i, j) for i, j in permutations(ids, 2) if valid((i, j)) and not valid((j, i))]
    out["peak_arrivals"] = max(map(r.count, r), default=0)
    out["release_count"] = len(set(r))
    out["capacity"] = sum(w[i] for i in ids if r[i] + p[i] <= d[i])
    out["span"] = max(d) - min(r) if rows else 0
    out["windows"] = [sum(a <= t < b for a, _, b, _ in rows) for t in slots]
    out["compulsory"] = [
        sum(a + size <= b and b - size <= t < a + size for a, size, b, _ in rows)
        for t in slots
    ]
    out["pressure"] = max(0, max(
        sum(size for l, size, h, _ in rows if l >= a and h <= b) - (b - a)
        for a, b in combinations(range(13), 2)
    ))
    out["tight"] = out["slack"].count(0)
    out["value"] = sum(w)
    out["latest"] = [b - size for _, size, b, _ in rows]

    free = [0, 0]
    load = [0, 0]
    for i in fifo:
        m = free.index(min(free))
        free[m] = max(free[m], r[i]) + p[i]
        load[m] += p[i]
    out["two_finish"] = max(free)
    out["two_load"] = tuple(load)

    for policy in ("preempt", "remaining", "round"):
        left = p.copy()
        queue, done, times = [], [], []
        last = None
        switches = 0
        for t in range(max(r, default=0) + sum(p)):
            queue.extend(i for i in ids if r[i] == t)
            if last is not None and left[last]:
                queue.append(last)
            if not queue:
                last = None
                continue
            if policy != "round":
                priority = left if policy == "remaining" else d
                queue.sort(key=lambda i: (priority[i], i))
            i = queue.pop(0)
            switches += last is not None and last != i
            left[i] -= 1
            if not left[i]:
                done.append(i)
                times.append(t + 1)
            last = i
        out[policy] = sum(times) if policy == "remaining" else done
        if policy == "preempt":
            out["switches"] = switches

    full = frozenset(ids)
    ways, value, fleet = {}, {}, {}
    route = ()
    best = -1
    essential = full
    out.update(chain=0, pack=0, exact=0, balance=sum(p), breaks=0)
    for k in range(len(ids) + 1):
        for sub in combinations(ids, k):
            s = frozenset(sub)
            size = sum(p[i] for i in sub)
            reward = sum(w[i] for i in sub)
            value[s] = reward
            if size <= 6:
                out["pack"] = max(out["pack"], reward)
            out["exact"] += size == 6
            out["balance"] = min(out["balance"], abs(sum(p) - 2 * size))
            if valid(sub):
                out["chain"] = k
            options = [order for order in permutations(sub) if valid(order)]
            ways[s] = len(options)
            if options:
                if reward > best:
                    best, essential = reward, s
                elif reward == best:
                    essential = essential & s
                route = min(route, options[0], key=lambda q: (-len(q), -value[frozenset(q)], q))
                if any(valid(q, mode="break") for q in options):
                    out["breaks"] = max(out["breaks"], reward)
                fleet[s] = int(bool(s))
            else:
                fleet[s] = min((1 + fleet[s - a] for a in ways if a and a <= s and ways[a]), default=99)
    out["fleet"] = fleet[full] if fleet[full] <= len(rows) else -1
    out["best_reward"] = best
    out["best_route"] = list(route)
    out["ways"] = ways[full]
    out["essential"] = sorted(essential)
    out["split"] = sum(ways[a] * ways[full - a] for a in ways)
    ok = [a for a in ways if ways[a]]
    out["two_reward"] = max(value[a] + value[b] for a in ok for b in ok if not a & b)
    orders = list(permutations(ids))
    out["blackouts"] = [t for t in slots if any(valid(q, block=t) for q in orders)]
    for name, mode in (("makespan", None), ("overtime", "day"), ("batch", "batch")):
        out[name] = min(max(run(q, mode), default=0) for q in orders)
    out["penalty"] = min(sum(w[i] * max(0, f - d[i]) for i, f in zip(q, run(q))) for q in orders)
    out["flow"] = list(min(orders, key=lambda q: sum(run(q))))
    out["extension"] = min(max([0] + [f - d[i] for i, f in zip(q, run(q))]) for q in orders)
    return {"job_" + name: result for name, result in out.items()}

"""Independent expected values for Print production lines."""

from collections import Counter
from itertools import groupby
from random import Random

KEYS = "abcd"


def spans(a):
    return ((i, j) for i in range(len(a)) for j in range(i + 1, len(a) + 1))


def line_ink(rows):
    b = dict.fromkeys(KEYS, 0)
    taken = waste = 0
    for k, op, n in rows:
        if op == "A":
            waste += max(0, b[k] + n - 12)
            b[k] = min(12, b[k] + n)
        elif op == "B":
            x = min(b[k], n)
            b[k] -= x
            taken += x
        else:
            waste += b[k]
            b[k] = 0
    return taken, waste, tuple(b.values())


def line_plates(rows):
    s = {k: [] for k in KEYS}
    out = []
    for k, op, n in rows:
        stack = s[k]
        if op == "A":
            stack.append(n)
        if op == "B" and stack:
            out.append(stack.pop())
        if op == "C" and len(stack) > 1:
            stack[-2:] = stack[-2:][::-1]
    return tuple(out), tuple(x[-1] if x else 0 for x in s.values())


def line_rewind(rows):
    s = []
    high = count = 0
    for k, op, n in rows:
        if op == "A":
            s.extend([k] * n)
        elif op == "B":
            del s[-n:]
        else:
            count += s.count(k)
            s = [x for x in s if x != k]
        high = max(high, len(s))
    return tuple(s), high, count


def line_queue(rows):
    q, out, d = [], [], 0
    for k, op, n in rows:
        if op == "A":
            if k in q:
                d += 1
            else:
                q.append(k)
        elif op == "B":
            out += q[:n]
            del q[:n]
        elif k in q:
            q.remove(k)
            q.insert(0, k)
    return tuple(out), tuple(q), d


def line_stock(rows):
    left = low = 10
    bad = []
    for i, (_, op, n) in enumerate(rows):
        if op == "B":
            left += n
        elif op == "C":
            left = n
        elif left >= n:
            left -= n
        else:
            bad.append(i)
        low = min(low, left)
    return tuple(bad), left, low


def line_lock(rows):
    until = dict.fromkeys(KEYS, -1)
    blocked = []
    good = 0
    for i, (k, op, n) in enumerate(rows):
        if op == "C":
            until[k] = -1
        elif op == "A":
            if until[k] < i:
                until[k] = i + n
        elif i <= until[k]:
            blocked.append(i)
        else:
            good += n
    return tuple(blocked), good


def line_batch(rows):
    b = dict.fromkeys(KEYS, 0)
    out = []
    waste = 0
    for k, op, n in rows:
        if op == "A":
            q, b[k] = divmod(b[k] + n, 8)
            out += [8] * q
        else:
            if op == "C":
                waste += b[k]
            elif b[k]:
                out.append(b[k])
            b[k] = 0
    return tuple(out), waste, sum(b.values())


def line_proof(rows):
    pending = {}
    ok = []
    bad = 0
    for i, (k, op, n) in enumerate(rows):
        if op == "A":
            pending[k] = n, i
        elif op == "C":
            pending.pop(k, None)
        elif k in pending and pending[k][0] == n:
            ok.append(pending.pop(k)[1])
        else:
            bad += 1
    return tuple(ok), bad, tuple(sorted(i for _, i in pending.values()))


def line_recent(rows):
    cache, out, hits = [], [], 0
    for k, op, n in rows:
        if k in cache:
            cache.remove(k)
            hits += op != "C"
        if op != "C":
            cache.insert(0, k)
            if len(cache) > 2:
                out.append(cache.pop())
    return hits, tuple(out), tuple(cache)


def line_duplex(rows):
    q = {k: [] for k in KEYS}
    pairs = lost = wait = 0
    for i, (k, op, n) in enumerate(rows):
        if op == "A":
            q[k] += [i] * n
        elif op == "C":
            q[k].clear()
        else:
            used = q[k][:n]
            del q[k][:n]
            pairs += len(used)
            lost += n - len(used)
            wait += sum(i - j for j in used)
    return pairs, lost, wait


def line_transfer(rows):
    b = dict.fromkeys(KEYS, 0)
    total = 0
    for k, op, n in rows:
        j = KEYS[(KEYS.index(k) + 1) % 4]
        if op == "A":
            b[k] += n
        elif op == "B":
            x = min(n, b[k])
            b[k] -= x
            b[j] += x
            total += x
        else:
            b[k], b[j] = b[j], b[k]
    return total, tuple(b.values())


def line_alarm(rows):
    prev = dict.fromkeys(KEYS, 0)
    active, trips = set(), []
    for i, (k, op, n) in enumerate(rows):
        if n <= 2:
            active.discard(k)
        if k not in active and min(n, prev[k]) >= 6:
            active.add(k)
            trips.append(i)
        prev[k] = n
    return tuple(trips), tuple(sorted(active))


def line_wheel(rows):
    a = list(KEYS)
    out = []
    for k, op, n in rows:
        if op == "A":
            a = a[n % 4 :] + a[: n % 4]
        elif op == "B":
            a[:n] = a[:n][::-1]
        else:
            out.append(a[0])
            a = a[1:] + a[:1]
    return tuple(out), tuple(a)


def line_quota(rows):
    b = dict.fromkeys(KEYS, 0)
    yes = []
    lost = peak = 0
    for i, (k, op, n) in enumerate(rows):
        if op == "C":
            b = dict.fromkeys(KEYS, 0)
        elif op == "B":
            b[k] = max(0, b[k] - n)
        elif b[k] + n <= 10:
            b[k] += n
            yes.append(i)
        else:
            lost += n
        peak = max(peak, sum(b.values()))
    return tuple(yes), lost, peak


def line_shift(rows):
    start, d = {}, []
    for i, (k, op, n) in enumerate(rows):
        if op == "A":
            start.setdefault(k, i)
        elif op == "C":
            d.extend(i - j for j in start.values())
            start.clear()
        elif k in start:
            d.append(i - start.pop(k))
    return sum(d), max(d, default=0), tuple(sorted(start))


def line_steady(rows):
    a = [n for k, o, n in rows]
    _, i, s = min(
        [(-len(t), i, sum(t)) for i, j in spans(a) if max(t := a[i:j]) - min(t) <= 2]
        or [(0, -1, 0)]
    )
    return i, -_, s


def line_cover(rows):
    a = [k for k, o, n in rows]
    d, s, i = min(
        [
            (j - i, -sum(n for k, o, n in rows[i:j]), i)
            for i, j in spans(a)
            if set(a[i:j]) == set(a)
        ]
        or [(0, 0, -1)]
    )
    return i, d, -s


def line_echo(rows):
    last, g = {}, []
    for i, (k, o, n) in enumerate(rows):
        if k in last:
            g.append((i - last[k], k))
        last[k] = i
    d = min((d for d, k in g), default=0)
    a = [k for x, k in g if x == d]
    return d, tuple(sorted(set(a))), len(a)


def line_runs(rows):
    a, d = [], []
    for k, g in groupby(rows, key=lambda r: r[0]):
        vals = [n for _, _, n in g]
        a.append((k, sum(vals)))
        d.append(len(vals))
    return tuple(a), max(d, default=0), d.count(1)


def line_peaks(rows):
    a = [n for k, o, n in rows]
    out = []
    total = 0
    for i, j in spans(a):
        if i and j < len(a) and a[i - 1] < a[i] > a[j] and len(set(a[i:j])) == 1:
            out.append(i)
            total += sum(a[i:j])
    return tuple(out), total


def line_bind(rows):
    b, out = [], []
    for k, o, n in rows:
        i = next((i for i, x in enumerate(b) if x >= n), len(b))
        if i == len(b):
            b.append(12)
        b[i] -= n
        out.append(i)
    return tuple(out), tuple(b)


def line_dry(rows):
    c = Counter(t for i, (_, _, n) in enumerate(rows) for t in range(i, i + n))
    m = max(c.values(), default=0)
    a = [t for t in c if c[t] == m]
    return m, min(a, default=-1), len(a)


def line_profit(rows):
    a = [n * {"A": 1, "B": -1, "C": 0}[o] for k, o, n in rows]
    x, d, i = max(((sum(a[i:j]), i - j, -i) for i, j in spans(a)), default=(0, 0, 1))
    return x, -i, -d


def line_stairs(rows):
    a = [n for k, o, n in rows]
    paths = [()]
    for i, x in enumerate(a):
        paths.append(
            min((p for p in paths if not p or a[p[-1]] < x), key=lambda p: (-len(p), p))
            + (i,)
        )
    p = min(paths, key=lambda p: (-len(p), p))
    return p, tuple(a[i] for i in p)


def line_switches(rows):
    c = Counter((a[0], b[0]) for a, b in zip(rows, rows[1:]) if a[0] != b[0])
    m = max(c.values(), default=0)
    return tuple(sorted(k for k in c if c[k] == m)), m, len(c)


def line_pair(rows):
    left, out = [], []
    for i, (k, o, n) in enumerate(rows):
        for j in left:
            if rows[j][0] != k and rows[j][2] + n == 10:
                out.append((j, i))
                left.remove(j)
                break
        else:
            left.append(i)
    return tuple(out), tuple(left)


def line_split(rows):
    a = [n for k, o, n in rows]
    d = {i: abs(sum(a[:i]) - sum(a[i:])) for i in range(1, len(a))}
    m = min(d.values(), default=0)
    return tuple(i for i in d if d[i] == m), m


def line_schedule(rows):
    end = 0
    out = []
    for t, i in sorted((i + n, i) for i, (k, o, n) in enumerate(rows)):
        if i >= end:
            end = t
            out.append(i)
    return tuple(out), sum(rows[i][2] for i in out)


def line_rank(rows):
    a = []
    for k in KEYS:
        v = sorted(n for x, o, n in rows if x == k)
        if v:
            a.append((-v[(len(v) - 1) // 2], -len(v), k))
    a.sort()
    return tuple(k for x, y, k in a), tuple(-x for x, y, k in a)


def line_spoil(rows):
    a = []
    for i, j in spans(rows):
        c = Counter()
        for k, o, n in rows[i:j]:
            c[o] += n
        if c["A"] == c["B"] > 0:
            a.append((j - i, -i))
    d, s = max(a, default=(0, 1))
    return len(a), d, -s


REPORTS = (
    line_ink,
    line_plates,
    line_rewind,
    line_queue,
    line_stock,
    line_lock,
    line_batch,
    line_proof,
    line_recent,
    line_duplex,
    line_transfer,
    line_alarm,
    line_wheel,
    line_quota,
    line_shift,
    line_steady,
    line_cover,
    line_echo,
    line_runs,
    line_peaks,
    line_bind,
    line_dry,
    line_profit,
    line_stairs,
    line_switches,
    line_pair,
    line_split,
    line_schedule,
    line_rank,
    line_spoil,
)


def samples():
    for spec in (
        "",
        "aA1",
        "bB9",
        "dC5",
        "aA5 bB5 aA5 bB5",
        "aA6 aA6 aB6 aB1 aC1 aA8 aA9 aA2",
        "bA1 dA1 bC2 dB1",
        "aA1 bA2 cA3 dA4 aA5 bA6 cA7 dA8 aA9",
        "aB9 aB8 bC4 aA4 cA4 dC2 dA1 dB1",
        "cA9 cA9 cC2 cB8 cA1 cB1",
        "aA8 bA4 cA6 dC2 aB8 bC1 dB8 aB3 cB6 dA2",
        "aA3 bA3 aA3 bA3 aA3",
        "cA5 cA5 cB5 cB5 cC5",
        "dA2 bB2 dB2 aC2 aA1 bA9 aB1 bB9",
        "aA2 aB1 aB2 aA4 aB4 aA6 aC1 aA1 aB1",
        "dA9 dB7 aC2 dA1 dA9 aA1 aB1 dC2",
    ):
        yield [(s[0], s[1], int(s[2:])) for s in spec.split()]
    rng = Random(3271)
    for size in range(3, 30):
        yield [
            (rng.choice(KEYS), rng.choice("ABC"), rng.randint(1, 9))
            for _ in range(size)
        ]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

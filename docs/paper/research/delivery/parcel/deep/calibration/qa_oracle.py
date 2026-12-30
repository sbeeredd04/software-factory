"""Reference schedules for the proof inspection desk."""

from itertools import combinations, permutations, product
from random import Random


def qa_interrupt(r):
    """Each tick run one unit of the released unfinished job with least remaining work, then earliest due date. Return (run indices per busy tick, completion order, total positive tardiness)."""
    left = [x[2] for x in r]
    log, done = [], []
    t = late = 0
    while any(left):
        ready = [i for i, (k, a, p, d) in enumerate(r) if a <= t and left[i]]
        t += 1
        if ready:
            i = min(ready, key=lambda i: (left[i], r[i][3]))
            log.append(i)
            left[i] -= 1
            if not left[i]:
                done.append(i)
                late += max(0, t-r[i][3])
    return tuple(log), tuple(done), late


def qa_slice(r):
    """Serve a FIFO queue for two units per turn or until done. Admit releases during and at the end of each turn before requeuing the unfinished job. Return (turns as (index,start,length), finish times in input order)."""
    pending = sorted(range(len(r)), key=lambda i: r[i][1])
    left = [x[2] for x in r]
    q, log, end = [], [], [0]*len(r)
    t = 0
    while q or pending:
        if not q:
            t = r[pending[0]][1]
            while pending and r[pending[0]][1] <= t:
                q.append(pending.pop(0))
        i = q.pop(0)
        n = min(left[i], 2)
        log.append((i, t, n))
        t += n
        end[i] = t
        left[i] -= n
        while pending and r[pending[0]][1] <= t:
            q.append(pending.pop(0))
        if left[i]:
            q.append(i)
    return tuple(log), tuple(end)


def qa_mount(r):
    """Dispatch in input order to two desks. After release and desk availability, mounting costs two ticks if changing a nonempty desk's ink. Choose earliest finish then lower desk number. Return ((desk,start of mounting,finish) per job, total mounting time)."""
    end, ink = [0, 0], [None, None]
    log, cost = [], 0
    for k, a, p, d in r:
        f, j, s = min((max(a, end[j])+p+2*(ink[j] not in (None, k)), j, max(a, end[j]))
                      for j in range(2))
        cost += f-s-p
        end[j], ink[j] = f, k
        log.append((j, s, f))
    return tuple(log), cost


def qa_bundle(r):
    """At each free instant take the earliest due ready job and up to two more ready jobs of its ink by due date. Inspect together for maximum duration. Return (batches as (indices in selection order,finish), sorted tardy job indices)."""
    todo = list(range(len(r)))
    log, bad = [], []
    t = 0
    while todo:
        t = max(t, min(r[i][1] for i in todo))
        q = sorted((i for i in todo if r[i][1] <= t), key=lambda i: r[i][3])
        group = tuple(i for i in q if r[i][0] == r[q[0]][0])[:3]
        t += max(r[i][2] for i in group)
        log.append((group, t))
        for i in group:
            todo.remove(i)
            if t > r[i][3]:
                bad.append(i)
    return tuple(log), tuple(sorted(bad))


def qa_expire(r):
    """When free, discard all ready jobs that can no longer finish on time in index order, then start the longest surviving ready job. Return (service order, discard order, idle ticks before last decision including initial idle)."""
    q = list(range(len(r)))
    t = idle = 0
    ok, bad = [], []
    while q:
        gap = max(0, min(r[i][1] for i in q)-t)
        t += gap
        idle += gap
        for i in q[:]:
            if r[i][1] <= t and t+r[i][2] > r[i][3]:
                bad.append(i)
                q.remove(i)
        ready = [i for i in q if r[i][1] <= t]
        if ready:
            i = max(ready, key=lambda i: r[i][2])
            q.remove(i)
            ok.append(i)
            t += r[i][2]
    return tuple(ok), tuple(bad), idle


def qa_cool(r):
    """An ink must rest three ticks after each finish. Always take the earliest feasible start, then least slack (due minus finish). Return (schedule of (index,start), ticks idle solely for cooling while released work waits)."""
    q = list(range(len(r)))
    t = wait = 0
    cool, log = {}, []
    while q:
        s, _, i = min((max(t, r[i][1], cool.get(r[i][0], 0)), r[i][3]-r[i][2], i) for i in q)
        wait += s-max(t, min(r[j][1] for j in q))
        log.append((i, s))
        q.remove(i)
        t = s+r[i][2]
        cool[r[i][0]] = t+3
    return tuple(log), wait


def qa_blackout(r):
    """Process in input order. Desk closes for ticks 4 and 5 in every seven starting at tick zero. Jobs may pause only for closure. Return (actual first working ticks, finish times, indices interrupted after starting)."""
    t = 0
    starts, ends, split = [], [], []
    for i, (k, a, p, d) in enumerate(r):
        t = max(a, t)
        while t%7 in (4, 5):
            t += 1
        starts.append(t)
        while p:
            p -= t%7 not in (4, 5)
            t += 1
        if t-starts[-1] > r[i][2]:
            split.append(i)
        ends.append(t)
    return tuple(starts), tuple(ends), tuple(split)


def qa_retake(r):
    """In release order use a single desk. Each late first inspection generates one extra inspection of half duration rounded up released two ticks after finishing. Merge retries by release, preferring originals on ties. Return (all visits as (index,finish), retry indices in service order)."""
    q = [(a, 0, i, p) for i, (k, a, p, d) in enumerate(r)]
    t = 0
    visits, retries = [], []
    while q:
        q.sort(reverse=True)
        a, repeat, i, p = q.pop()
        t = max(t, a)+p
        visits.append((i, t))
        if repeat:
            retries.append(i)
        elif t > r[i][3]:
            q.append((t+2, 1, i, (p+1)//2))
    return tuple(visits), tuple(retries)


def qa_tandem(r):
    """In input order each job uses a scanner for its duration then a lamp for its ink number plus one ticks. The scanner stays blocked until the lamp accepts the job. Return ((scan start,lamp start,lamp finish) per job, total blocked ticks)."""
    scan = lamp = blocked = 0
    log = []
    for k, a, p, d in r:
        s = max(scan, a)
        scan = max(s+p, lamp)
        blocked += scan-s-p
        lamp = scan+k+1
        log.append((s, scan, lamp))
    return tuple(log), blocked


def qa_age(r):
    """When free choose a ready job minimizing due date minus twice the number of full three-tick periods waited since release, then shortest duration. Return (service order, effective dates at dispatch, maximum wait)."""
    q = list(range(len(r)))
    t = wait = 0
    order, dates = [], []
    while q:
        t = max(t, min(r[i][1] for i in q))
        date, p, i = min((r[i][3]-2*((t-r[i][1])//3), r[i][2], i)
                         for i in q if r[i][1] <= t)
        order.append(i)
        dates.append(date)
        wait = max(wait, t-r[i][1])
        q.remove(i)
        t += p
    return tuple(order), tuple(dates), wait


def subsets(r):
    for n in range(len(r)+1):
        yield from combinations(range(len(r)), n)


def qa_reserve(r):
    """Choose fixed intervals starting at release with no overlap and no repeated ink. Maximize total duration then count. Return (total duration, chosen indices ascending)."""
    def score(g):
        return -sum(r[i][2] for i in g), -len(g), g
    def fits(i, j):
        k, a, p, d = r[i]
        h, b, q, e = r[j]
        return k != h and (a+p <= b or b+q <= a)
    n, _, g = min(score(g) for g in subsets(r) if all(fits(*pair) for pair in combinations(g, 2)))
    return -n, g


def qa_pack(r):
    """Choose an input subsequence runnable by all its deadlines, starting each as early as possible. Maximize count then minimize final finish. Return (chosen indices, final finish, number tied before index tie break)."""
    options = []
    for g in subsets(r):
        t = 0
        for i in g:
            k, a, p, d = r[i]
            t = max(t, a)+p
            if t > d:
                break
        else:
            options.append((-len(g), t, g))
    n, t, g = min(options)
    return g, t, sum(x[:2] == (n, t) for x in options)


def qa_order(r):
    """Permute all jobs starting each as soon as possible. Minimize total positive tardiness then number of ink switches then finish. Return (order, total positive tardiness, switches, finish)."""
    def cost(g):
        t = late = switches = 0
        ink = None
        for i in g:
            k, a, p, d = r[i]
            t = max(t, a)+p
            late += max(0, t-d)
            switches += ink not in (None, k)
            ink = k
        return late, switches, t, g
    x, y, z, g = min(map(cost, permutations(range(len(r)))))
    return g, x, y, z


def qa_balance(r):
    """Assign all jobs to desks 0 or 1, preserving input order per desk. Start each ASAP. Minimize latest finish then difference of desk finishes. Return (desk per job, finishes by desk, count of optimal assignments before index tie break)."""
    scores = []
    for g in product(range(2), repeat=len(r)):
        t = [0, 0]
        for j, (k, a, p, d) in zip(g, r):
            t[j] = max(t[j], a)+p
        scores.append((max(t), abs(t[1]-t[0]), g, tuple(t)))
    a, b, g, f = min(scores)
    return g, f, sum(s[:2] == (a, b) for s in scores)


def qa_witness(r):
    """Pick minimum integer ticks hitting each inclusive release-to-due window at least once. Return (lexicographically first tick tuple, count of minimum solutions, ticks common to all sorted)."""
    domain = sorted({v for _, a, _, d in r for v in range(a, d+1)})
    for n in range(len(r)+1):
        opts = [g for g in combinations(domain, n)
                if all(any(a <= t <= d for t in g) for _, a, _, d in r)]
        if opts:
            return opts[0], len(opts), tuple(sorted(set.intersection(*map(set, opts))))


def qa_chain(r):
    """Find longest input subsequence of strictly increasing due dates with neighboring inks different and neighboring fixed jobs separated (earlier release plus duration at most next release). Return (indices, sum of durations, number of longest chains)."""
    def edge(i, j):
        k, a, p, d = r[i]
        return k != r[j][0] and d < r[j][3] and a+p <= r[j][1]
    opts = [g for g in subsets(r) if all(map(edge, g, g[1:]))]
    g = min(opts, key=lambda g: -len(g))
    return g, sum(r[i][2] for i in g), sum(len(h) == len(g) for h in opts)


def qa_split(r):
    """Cut input into consecutive nonempty batches of at most three distinct-ink jobs with no ink repeated within a batch. Start a batch once all released and previous done. Duration is maximum in batch. Minimize finish then batch count. Return (exclusive batch end indices, finish)."""
    def solve(i, t, cuts):
        if i == len(r):
            return t, len(cuts), cuts
        choices = []
        for j in range(i+1, min(i+3, len(r))+1):
            inks, a, p, d = zip(*r[i:j])
            if len(set(inks)) == j-i:
                choices.append(solve(j, max(t, *a)+max(p), cuts+(j,)))
        return min(choices)
    t, _, g = solve(0, 0, ())
    return g, t


def qa_pair(r):
    """Form disjoint pairs with different inks and a common feasible start for their parallel inspection (both finish on time). Maximize pairs then minimize sum of absolute duration differences. Return (sorted increasing index pairs, difference sum, unpaired indices ascending)."""
    def solve(q):
        if not q:
            return 0, 0, ()
        i, *rest = q
        k, a, p, d = r[i]
        opts = [solve(rest)]
        for j in rest:
            h, b, w, e = r[j]
            if k != h and max(a, b) <= min(d-p, e-w):
                n, x, g = solve([v for v in rest if v != j])
                opts.append((n-1, x+abs(p-w), ((i, j),)+g))
        return min(opts)
    _, x, g = solve(range(len(r)))
    return g, x, tuple(i for i in range(len(r)) if all(i not in pair for pair in g))


def qa_cover(r):
    """Select jobs whose fixed release-start intervals jointly cover every busy tick of the full set. Minimize total duration then job count. Return (ascending indices, redundant work ticks counting multiplicity)."""
    ticks = [set(range(a, a+p)) for k, a, p, d in r]
    full = set().union(*ticks)
    x, _, g = min((sum(len(ticks[i]) for i in g), len(g), g) for g in subsets(r)
                  if set().union(*(ticks[i] for i in g)) == full)
    return g, x-len(full)


def qa_route(r):
    """Visit every observed ink once in any order, beginning at ink zero. Travel costs absolute ink difference before each visit. Run its jobs in input order ASAP. Minimize late count then finish. Return (ink order, late indices in service order, finish)."""
    def cost(g):
        t = prev = 0
        bad = []
        for ink in g:
            t += abs(ink-prev)
            prev = ink
            for i, (k, a, p, d) in enumerate(r):
                if k == ink:
                    t = max(t, a)+p
                    if t > d:
                        bad.append(i)
        return len(bad), t, g, tuple(bad)
    _, t, g, bad = min(map(cost, permutations(sorted({x[0] for x in r}))))
    return g, bad, t


def qa_pressure(r):
    """Consider every window from some release to some strictly later due date. Count only jobs released and due inside (both bounds inclusive). Return (maximum total duration minus window length, sorted (start,end) attaining it, indices included in all winners ascending). Empty returns (0,(),())."""
    if not r:
        return 0, (), ()
    windows = {}
    for _, a, _, _ in r:
        for _, _, _, d in r:
            if d > a:
                g = {i for i, (_, b, _, e) in enumerate(r) if a <= b and e <= d}
                windows[a, d] = sum(r[i][2] for i in g)+a-d, g
    n = max(x for x, g in windows.values())
    w = sorted(k for k in windows if windows[k][0] == n)
    return n, tuple(w), tuple(sorted(set.intersection(*(windows[k][1] for k in w))))


def qa_insert(r):
    """Insert each incoming job into the current sequence at the position minimizing total positive tardiness on ASAP replay, then finish, then earliest insertion position. Return (insertion positions, final order, final total tardiness)."""
    q, log = [], []
    late = 0
    for i in range(len(r)):
        options = []
        for j in range(i+1):
            t = cost = 0
            for v in q[:j]+[i]+q[j:]:
                k, a, p, d = r[v]
                t = max(t, a)+p
                cost += max(0, t-d)
            options.append((cost, t, j))
        late, _, j = min(options)
        q.insert(j, i)
        log.append(j)
    return tuple(log), tuple(q), late


def qa_backfill(r):
    """In input order place each job as late as possible between release and due without overlap. Reject if impossible. Return (sorted (start,index) reservations, rejected indices in order, count of distinct occupied runs of consecutive ticks)."""
    used, log, bad = set(), [], []
    for i, (k, a, p, d) in enumerate(r):
        for t in range(d-p, a-1, -1):
            if used.isdisjoint(range(t, t+p)):
                used.update(range(t, t+p))
                log.append((t, i))
                break
        else:
            bad.append(i)
    return tuple(sorted(log)), tuple(bad), sum(t-1 not in used for t in used)


def qa_clash(r):
    """Link jobs of different inks with overlapping fixed release-start intervals. Return (connected components as sorted index tuples in smallest-index order including isolates, all indices of maximum degree ascending, edge count)."""
    adj = [set() for x in r]
    for i, j in combinations(range(len(r)), 2):
        k, a, p, d = r[i]
        h, b, q, e = r[j]
        if k != h and a < b+q and b < a+p:
            adj[i].add(j)
            adj[j].add(i)
    groups = []
    unseen = set(range(len(r)))
    while unseen:
        g = {min(unseen)}
        while unseen & g:
            i = min(unseen & g)
            unseen.remove(i)
            g.update(adj[i])
        groups.append(tuple(sorted(g)))
    degree = list(map(len, adj))
    return tuple(groups), tuple(i for i, n in enumerate(degree) if n == max(degree)), sum(degree)//2


def qa_trim(r):
    """Scan in due order, ignoring releases. Append each job and if cumulative retained duration exceeds this due date eject one longest retained job (highest index on ties). Return (ejection order, retained order, retained completion times from zero)."""
    q, bad = [], []
    for i in sorted(range(len(r)), key=lambda i: r[i][3]):
        q.append(i)
        if sum(r[j][2] for j in q) > r[i][3]:
            j = max(q, key=lambda j: (r[j][2], j))
            q.remove(j)
            bad.append(j)
    return tuple(bad), tuple(q), tuple(sum(r[j][2] for j in q[:i+1]) for i in range(len(q)))


def qa_spill(r):
    """At release admit each job to a waiting room of capacity three, ejecting latest due then highest index on overflow. After all admissions each tick, if free serve earliest due. Return (ejection order, service order, finish)."""
    t, q, bad, log = 0, [], [], []
    for s in range(1+max((x[1] for x in r), default=0)+sum(x[2] for x in r)):
        for i, (k, a, p, d) in enumerate(r):
            if a == s:
                q.append((d, i))
                q.sort()
                if len(q) > 3:
                    bad.append(q.pop()[1])
        if t <= s and q:
            i = q.pop(0)[1]
            log.append(i)
            t = s+r[i][2]
    return tuple(bad), tuple(log), t


def qa_repair(r):
    """Delete exactly one job. Replay the rest ASAP in input order. Minimize number late then total positive tardiness. Return (all optimal deleted indices ascending, late count, total tardiness). Empty gives ((),0,0)."""
    scores = []
    for i in range(len(r)):
        t = count = cost = 0
        for k, a, p, d in r[:i]+r[i+1:]:
            t = max(a, t)+p
            count += t > d
            cost += max(0, t-d)
        scores.append((count, cost))
    best = min(scores, default=(0, 0))
    return tuple(i for i, x in enumerate(scores) if x == best), *best


def qa_relay(r):
    """Reserve fixed release-start jobs by release. Reuse an idle desk with matching last ink if possible, otherwise any idle desk. Within each preference choose most recent finish. Open the next desk if needed. Return (desk numbers in input order, ink changes, last finishes by desk)."""
    desks, ids = [], [0]*len(r)
    changes = 0
    for i in sorted(range(len(r)), key=lambda i: r[i][1]):
        k, a, p, d = r[i]
        opts = [(h != k, -t, j) for j, (h, t) in enumerate(desks) if t <= a]
        if opts:
            x, _, j = min(opts)
            changes += x
            desks[j] = k, a+p
        else:
            j = len(desks)
            desks.append((k, a+p))
        ids[i] = j
    return tuple(ids), changes, tuple(t for k, t in desks)


def qa_drift(r):
    """Find a longest consecutive input block feasible ASAP by all due dates even with one tick setup after release on each ink change. Prefer least idle time between jobs excluding setup then earliest start. Return (indices, finishes, idle). Empty or impossible gives ((),(),0)."""
    opts = [(0, 0, (), ())]
    for i in range(len(r)):
        t = idle = 0
        ends = []
        for j in range(i, len(r)):
            k, a, p, d = r[j]
            if j > i:
                idle += max(0, a-t)
            t = max(a, t)+p+int(j > i and r[j-1][0] != k)
            if t > d:
                break
            ends.append(t)
            opts.append((-len(ends), idle, tuple(range(i, j+1)), tuple(ends)))
    _, x, g, f = min(opts)
    return g, f, x


def qa_share(r):
    """Every tick cycle through inks starting at zero, skipping those without ready unfinished work. Run one tick of earliest due work for the chosen ink. Resume search at next ink, retaining position through idle ticks. Return (job indices in busy tick order, finishes in input order, total waits including pauses)."""
    left = [x[2] for x in r]
    t = pos = 0
    log, ends = [], [0]*len(r)
    while any(left):
        q = [((k-pos)%4, d, i) for i, (k, a, p, d) in enumerate(r) if left[i] and a <= t]
        t += 1
        if q:
            _, _, i = min(q)
            left[i] -= 1
            pos = (r[i][0]+1)%4
            ends[i] = t
            log.append(i)
    return tuple(log), tuple(ends), sum(ends)-sum(a+p for k, a, p, d in r)


REPORTS = tuple(v for k, v in globals().items() if k.startswith("qa_"))


def samples():
    yield []
    yield [(0, 0, 1, 1)]
    yield [(3, 6, 5, 7)]
    yield [(1, 2, 2, 6)]*6
    yield [(i%4, 0, 2, 4) for i in range(7)]
    rng = Random(8482)
    for i in range(28):
        yield [(rng.randrange(4), a, rng.randint(1, 5), a+rng.randint(1, 9))
               for a in (rng.randrange(8) for _ in range(4+i%4))]


def cases():
    for report in REPORTS:
        for rows in samples():
            yield report.__name__, rows, report(rows)

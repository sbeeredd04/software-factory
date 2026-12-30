"""Independent reference results for the marina reports."""

from collections import Counter
from itertools import groupby


LEVELS = (
    [],
    [-3],
    [0, 0, 0, 0, 0],
    [1, 4, 4, 3, 2, 1, 7, 0, 4, 5, 6],
    [-2, -3, -4, 1, 2, -3, 1, -2, -5, -6, 0, 4, -1, 4],
    [0, 6, 0, -6, 0, 6, -6, 0, 4, 4, 1, -3, -2, -5, 2],
    [-3, 3, 3, -3, 3, 3, -3, 3, 3, -3, 3, 3, -3],
    [0, -1, -2, -3, 0, 2, 3, 5, 0, -3, 0, 2, 0, -4, 0],
    [0, 1, 0, -1, 0, 1, 0, -1, 0, 1, 0, -1, 0],
    [3, 7, 7, 6, 5, -3, -4, -5, 2, 4, 5, -4, 1, 1, 2, -3, 4, 3],
    [-2, 1, 4, -1, 1, 2, 3, -2, 0, 2, 4, 3, 3, 3, 0, 2, 2, -3, -3],
    [0, 3, 1, 2, 0, -2, -4, -3, 0, 2, 5, 2, 0, 7, 3, 2, 0],
    [0, 5, 6, 7, 0, -9, -9, -8, 0, 6, 6, 6, 0, -3, -1, -3, 0, 8, 9, 10],
    [-1, 8, -2, -4, -2, -3, 1, 2, -2, 3, 3, -6, 3, -6, 3, 5, 5, 6, 3],
)


def _runs(x, key):
    start = 0
    for value, group in groupby(x, key):
        stop = start + len(list(group))
        yield start, stop - 1, value
        start = stop


def _levels(x):
    n = len(x)
    interior = range(1, n - 1)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    spans = [(i, i) for i in range(n)] + pairs
    yield 'crests', [(i, j, v) for i, j, v in _runs(x, None)
                     if i and j + 1 < n and x[i-1] < v > x[j+1]]
    floods = []
    start = None
    for i, v in enumerate(x + [1]):
        if start is None and v >= 4:
            start = i
        elif start is not None and v <= 1:
            floods.append((start, i-1, max(range(start, i), key=x.__getitem__)))
            start = None
    yield 'floods', floods
    yield 'drawdown', max(((i, j, x[i]-x[j]) for i, j in pairs if x[i] > x[j]),
                          key=lambda a: (a[2], a[0]-a[1], -a[0]), default=None)

    def width(i, j):
        return max(x[i:j+1]) - min(x[i:j+1])

    yield 'channel', min(((i, j) for i, j in spans if width(i, j) <= 2),
                         key=lambda a: (a[0]-a[1], width(*a), a[0]), default=None)
    nz = [i for i, v in enumerate(x) if v]
    yield 'crossings', [(j, 1 if x[j] > 0 else -1) for i, j in zip(nz, nz[1:])
                        if x[i]*x[j] < 0]
    negative = [(i, j) for i, j, low in _runs(x, lambda v: v < 0) if low]
    yield 'deficit', -sum(sum(x[i+1:j+1]) for i, j in negative if j-i >= 2)
    patch = x.copy()
    for i in interior:
        a, b, c = x[i-1:i+2]
        if abs(a-c) <= 1 and min(abs(a-b), abs(c-b)) >= 4:
            patch[i] = (a+c)//2
    yield 'patch', patch
    alarms = []
    for i in range(2, n):
        if (not alarms or i-alarms[-1] > 3) and sorted(x[i-2:i+1])[1] >= 3:
            alarms.append(i)
    yield 'alarm', alarms
    recovery = []
    for i, _ in negative:
        for j in range(i+1, n):
            if x[j] >= 2:
                recovery.append((i, j-i))
                break
    yield 'recovery', recovery
    yield 'ramp', max(((i, j, x[j]-x[i]) for i, j in pairs
                       if all(x[k] < x[k+1] for k in range(i, j))),
                      key=lambda a: (a[2], a[1]-a[0], -a[0]), default=None)
    zeros = [i for i, v in enumerate(x) if v == 0]
    yield 'excursion', [(i+1, j-1, sum(x[i+1:j])) for i, j in zip(zeros, zeros[1:])
                        if sum(x[i+1:j])]
    slots = []
    for i in range(n-2):
        if (not slots or i >= slots[-1]+3) and min(x[i:i+3]) > 0 and x[i+2] >= x[i]:
            slots.append(i)
    yield 'locks', slots
    filtered = x[:1]
    for v in x[1:]:
        filtered.append(max(filtered[-1]-2, min(filtered[-1]+2, v)))
    yield 'filter', filtered
    depths = [(i, min(max(x[:i]), max(x[i+1:])) - x[i]) for i in interior]
    yield 'basins', [(i, d) for i, d in depths if d > 0]
    medians = [(i, sorted(x[i-4:i+1])[2]) for i in range(4, n)]
    yield 'quantiles', [(i, v) for i, v in medians if abs(x[i]-v) >= 3]
    yield 'return', max(((i, j, x[i]) for i, j in pairs if x[i] == x[j] and width(i, j)),
                        key=lambda a: (a[1]-a[0], a[2], -a[0]), default=None)
    yield 'reversals', sum((x[i]-x[i-1])*(x[i+1]-x[i]) < 0 and
                           min(abs(x[i]-x[i-1]), abs(x[i+1]-x[i])) >= 2 for i in interior)
    yield 'calibrate', [min(6, max(-6, (v-x[0])//3 * 3)) for v in x]
    shoals = []
    for i, v in enumerate(x):
        if v <= -2:
            if not shoals or i-shoals[-1][-1] > 2:
                shoals.append([])
            shoals[-1].append(i)
    yield 'shoals', [(g[0], g[-1], len(g)) for g in shoals if len(g) >= 2]
    yield 'inventory', [(v, k, x.index(v)) for v, k in Counter(x).most_common() if k >= 2]
    tank = spill = 0
    for v in x:
        spill += max(0, tank+v-5)
        tank = min(5, max(0, tank+v))
    yield 'overflow', spill
    yield 'drift', max(((i, j, sum(x[i:j+1])) for i, j in pairs if sum(x[i:j+1]) > 0),
                       key=lambda a: (a[2], a[0]-a[1], -a[0]), default=None)
    yield 'islands', [(i, j, min(x[i:j+1])) for i, j, pos in _runs(x, lambda v: v > 0)
                      if pos and i and j+1 < n and max(x[i-1], x[j+1]) < 0]
    changes = []
    on = False
    for i in range(1, n):
        if (on and max(x[i-1:i+1]) <= 0) or (not on and min(x[i-1:i+1]) >= 2):
            on = not on
            changes.append((i, on))
    yield 'relay', changes
    trim = []
    for i in range(0, n, 4):
        block = x[i:i+4]
        if len(block) == 4:
            keep = sorted(range(4), key=block.__getitem__)[1:-1]
            block = [block[k] for k in sorted(keep)]
        trim.extend(block)
    yield 'trim', trim
    echo = [(d, sum(a == b for a, b in zip(x, x[d:]))) for d in range(1, min(5, n-1))]
    yield 'echo', max((a for a in echo if a[1]), key=lambda a: a[1], default=None)
    gains = {i: x[i] - min(x[max(0, i-3):i]) for i in range(1, n)}
    yield 'surge', [(i, g) for i, g in gains.items() if g >= 4 > gains.get(i-1, 0)]
    yield 'balance', min(interior, key=lambda i: abs(sum(x[:i])-sum(x[i+1:])), default=None)
    discharges = []
    tank = 0
    for i, v in enumerate(x):
        tank += max(0, v)
        if tank >= 4:
            discharges.append((i, 4))
            tank -= 4
    yield 'pumps', discharges
    chart = []
    for i in range(0, n-2, 3):
        if not chart or width(i, i+2) > chart[-1][-1]:
            chart.append((i, i+2, width(i, i+2)))
    yield 'chart', chart


# The compact input codes give boat, zone, start, duration and people.
MISSIONS = (
    '',
    'Ax020',
    'Ax021 Ax021 Bx220 Bx410 By532 Ay643',
    'Ax053 Ay122 Bx222 By332 Cx240 Az330 Bz220 Ax042 Ay730 Cz820',
    'Bx831 Bz620 Ax432 Ay721 Cx020 By143 Bx242 Bz620 Ax422 Ax421',
    'Az110 Bz410 Cy712 Ax443 Bx210 Cy142 Bz650 Ax523 Ax433 Bz920',
    'Ax520 Ax120 Bx332 Bz720 Ay221 By414 Ay610 Ax512 By414',
    'Ax120 Bx120 Cx120 Ay320 By320 Cy320 Az520 Bz520 Cz520',
    'Az743 Bz943 Ax033 Bx033 Cx412 Cy632 Ay411 By411 Ax011 Cx412',
    'Ay442 Bx310 Ax622 Cx170 Ay442 By621 Bz423 Cy872 Ax013 Az230 Cz512',
    'Ax033 Ax043 Ax044 Ax044 By430 Cx511 Ay530 Bx722 Ax740 Ax840 By921',
    'Dx013 Dx312 Dx610 Dx910 Ey212 Ey511 Ey911 Fx722',
    'Ez023 Ez412 Ez810 Fx323 Fy210 Fy543 Ex812 Fa330 Fa812',
    'Gx011 Gx110 Gx214 Gx310 Gx419 Gx510 Gy042 Gy711 Gy910',
    'Hz013 Iz813 Jz012 Kz813 Hx012 Ix712 Jy012 Ky712',
    'Rx031 Rx620 Rx920 Ry020 Ry420 Rz810 Rz010 Sz020 Sy910 Sx110',
    'Bx120 Bx110 Ay130 Cx440 Ax322 Bx433 Cx121 Ay533 Ax634 By920 Cy920',
)


def _missions(rows):
    from fractions import Fraction

    n = len(rows)
    boats = sorted({r[0] for r in rows})
    zones = sorted({r[1] for r in rows})
    per_boat = {b: [i for i, r in enumerate(rows) if r[0] == b] for b in boats}
    job = [set(range(s, e)) for _, _, s, e, _ in rows]
    active = sorted(set().union(*job))
    crew = {t: {rows[i][0] for i in range(n) if t in job[i]} for t in active}
    covered = {b: sum(b in v for v in crew.values()) for b in boats}
    people = [r[-1] for r in rows]
    total = {b: sum(people[i] for i in indices) for b, indices in per_boat.items()}
    yield 'clashes', [(i, j, len(job[i] & job[j])) for i in range(n) for j in range(i+1, n)
                      if rows[i][0] == rows[j][0] and rows[i][1] != rows[j][1]
                      and job[i] & job[j]]
    yield 'watch', sorted(covered.items(), key=lambda a: (-a[1], a[0]))
    yield 'peak', max(((t, len(v)) for t, v in crew.items()), key=lambda a: a[1], default=None)
    gaps = []
    for z in zones:
        times = sorted(set().union(*(job[i] for i in range(n) if rows[i][1] == z)))
        gaps.extend((z, a+1, b) for a, b in zip(times, times[1:]) if b-a >= 3)
    yield 'gaps', gaps
    ratio = {b: Fraction(total[b], sum(len(job[i]) for i in per_boat[b])) for b in boats}
    yield 'efficiency', max(boats, key=lambda b: (ratio[b], total[b]), default=None)
    yield 'repeat', sum(any(old[:2] == r[:2] and 0 <= r[2]-old[3] <= 3
                            for old in rows[:i]) for i, r in enumerate(rows))
    roster = []
    for z in zones:
        scores = []
        for b in boats:
            rescued = [p for boat, zone, s, e, p in rows if (boat, zone) == (b, z)]
            if rescued:
                scores.append((-sum(rescued), len(rescued), b))
        score, _, winner = min(scores)
        roster.append((z, winner, -score))
    yield 'roster', roster
    yield 'standby', sum(max(rows[i][3] for i in indices) - min(rows[i][2] for i in indices)
                         - covered[b] for b, indices in per_boat.items())
    relay = []
    for i, (boat, zone, _, end, _) in enumerate(rows):
        choices = [(s, -p, j) for j, (b, z, s, e, p) in enumerate(rows)
                   if b != boat and z == zone and s >= end]
        if choices:
            relay.append((i, min(choices)[2]))
    yield 'relay', relay
    counts = Counter()
    quota = []
    for i in sorted(range(n), key=lambda i: rows[i][3]):
        b = rows[i][0]
        if counts[b] < 5 <= counts[b] + people[i]:
            quota.append((b, i))
        counts[b] += people[i]
    yield 'quota', quota
    accepted = []
    for i in sorted(range(n), key=lambda i: (rows[i][3], -rows[i][2])):
        if people[i] and (not accepted or rows[i][2] >= rows[accepted[-1]][3]):
            accepted.append(i)
    yield 'shortlist', accepted
    visits = {b: {rows[i][1] for i in indices} for b, indices in per_boat.items()}
    pairs = [(b, c, len(visits[b] & visits[c])) for b in boats for c in boats if b < c]
    yield 'pairs', sorted((p for p in pairs if p[2] >= 2), key=lambda p: -p[2])
    seen = Counter()
    top = []
    for i in sorted(range(n), key=lambda i: (-people[i], len(job[i]))):
        z = rows[i][1]
        if seen[z] < 2:
            top.append(i)
        seen[z] += 1
    yield 'priority', top
    yield 'double', sum(len({rows[i][1] for i in range(n) if t in job[i]}) >= 2 for t in active)
    load = []
    streaks = []
    for b, indices in per_boat.items():
        best = min(indices, key=lambda i: (-people[i], rows[i][3]))
        load.append((b, people[best], best))
        for zero, group in groupby(indices, lambda i: people[i] == 0):
            if zero:
                run = list(group)
                streaks.append((b, run[0], run[-1], len(run)))
    yield 'load', load
    yield 'dry', min(streaks, key=lambda a: (-a[3], a[1]), default=None)
    changes = []
    previous = {}
    for i in sorted(range(n), key=lambda i: rows[i][2]):
        b, z = rows[i][:2]
        if b in previous and previous[b] != z:
            changes.append((i, previous[b], z))
        previous[b] = z
    yield 'reassign', changes
    winners = {}
    for i in sorted(range(n), key=lambda i: (-people[i], len(job[i]))):
        winners.setdefault(rows[i][:3], i)
    yield 'duplicate', [i for i in range(n) if i not in winners.values()]


# A token gives elapsed minutes since the previous event, incident and event.
LOGS = (
    '',
    '0Aa 2Az 4Ba',
    '0Ac 1Bc 1Ac 1Ac 0Aa 1Bz 1Bc 1Ba 1Az 0Ac 2Bz 1Aa',
    '2Bc 2Ba 2Bc 2Bc 2Bz 2Ac 2Az 2Ac 2Ac 2Ac 2Ac 2Az 2Bc',
    '0Ac 0Bc 0Cc 0Az 0Bz 0Cz 0Cc 0Bc 0Ac 0Ba 0Aa 0Cz',
    '1Ac 1Ac 3Ac 0Aa 3Az 2Ac 1Aa 0Ac 2Az 4Ac 1Ac 0Ac 3Az 2Cz',
    '1Ac 2Aa 1Bc 2Ba 1Az 1Bz 1Bz 1Ac 2Az 3Bc 3Ac 0Ac 0Ac',
    '0Az 1Ac 1Bc 1Ac 1Bc 1Ac 1Bc 0Aa 1Ba 0Cz 1Az 1Bz 4Cc 0Ca 3Cz',
    '0Aa 1Ba 2Ac 1Ba 1Aa 2Aa 1Az 3Az 1Bc 3Bz 0Bc 1Bc 2Bc 3Ba 3Bz',
    '0Cc 0Ac 2Ca 2Aa 3Az 2Cz 1Cz 1Bc 1Bz 2Ac 0Cc 2Aa 2Ca 1Bz',
    '1Ac 1Ac 1Ac 0Aa 1Az 0Bc 2Ba 2Bz 0Bc 0Ac 0Aa 2Az 0Ac 1Bc 1Bc 2Bz',
    '1Ac 2Az 4Bc 1Bz 3Cc 2Cz 4Ac 1Bc 3Aa 3Ba 1Cc 1Cc 2Cc 2Cz',
)


def _log(rows):
    opened = {}
    valid_calls = {}
    closures = {}
    hours = Counter()
    errors = Counter()
    waits, silent, reopened, idle, escalations = [], [], [], [], []
    backlog = latency = None
    active = 0
    for i, (minute, incident, event) in enumerate(rows):
        if i:
            previous = rows[i-1][0]
            elapsed = minute - previous
            if opened:
                active += elapsed
            elif elapsed:
                idle.append((previous, minute))
            for key, (_, ack, _) in opened.items():
                if ack is not None:
                    hours[key] += elapsed
        if event == 'call' and incident not in opened:
            opened[incident] = [i, None, 0]
            valid_calls.setdefault(incident, []).append(i)
            if incident in closures and minute-closures[incident] <= 3:
                reopened.append((incident, minute-closures[incident]))
        elif incident not in opened:
            errors[incident] += 1
        else:
            call, ack, ignored = opened[incident]
            duration = minute - rows[call][0]
            if event == 'clear':
                if ack is None:
                    silent.append((incident, call, i))
                elif latency is None or (-duration, call) < (-latency[1], latency[2]):
                    latency = (incident, duration, call)
                closures[incident] = minute
                del opened[incident]
            elif event == 'ack' and ack is None:
                opened[incident][1] = i
                if duration >= 2:
                    waits.append((incident, duration))
            else:
                errors[incident] += 1
                if event == 'call' and ack is None:
                    opened[incident][2] += 1
                    if ignored == 1:
                        escalations.append((incident, call, i))
        size = sum(v[1] is None for v in opened.values())
        if size and (not backlog or size > backlog[1]):
            backlog = (i, size)
    yield 'open', [(k, rows[v[0]][0], v[1] is not None) for k, v in opened.items()]
    yield 'wait', waits
    yield 'silent', silent
    yield 'backlog', backlog
    yield 'invalid', sorted(errors.items(), key=lambda a: (-a[1], a[0]))
    yield 'reopen', reopened
    yield 'active', active
    yield 'latency', latency
    yield 'idle', idle
    repeated = sorted((v[1], k, len(v)) for k, v in valid_calls.items() if len(v) > 1)
    yield 'repeaters', [(k, n) for _, k, n in repeated]
    yield 'hours', [(k, hours[k]) for k in sorted(valid_calls)]
    yield 'escalate', escalations


def cases():
    for levels in LEVELS:
        for name, result in _levels(levels):
            yield 'tide_' + name, levels.copy(), result
    for code in MISSIONS:
        rows = [(b, z, int(s), int(s)+int(d), int(p)) for b, z, s, d, p in code.split()]
        for name, result in _missions(rows):
            yield 'rescue_' + name, rows.copy(), result
    event_names = {'a': 'ack', 'c': 'call', 'z': 'clear'}
    for code in LOGS:
        rows = []
        minute = 0
        for delta, incident, event in code.split():
            minute += int(delta)
            rows.append((minute, incident, event_names[event]))
        for name, result in _log(rows):
            yield 'rescue_' + name, rows.copy(), result

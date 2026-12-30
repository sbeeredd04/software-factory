"""Roll workroom utilities. Functions accept plain Python values."""


from collections import deque, Counter
from functools import cache
from fractions import Fraction
from itertools import combinations, permutations, zip_longest
from graphlib import TopologicalSorter, CycleError
from heapq import heappush, heappop


def waste(length, cuts):
    return length - sum(cuts)


def charge(length, rate, minimum):
    return max(length * rate, minimum)


def bundles(length, size):
    return (length + size - 1) // size


def tag(material, width):
    return material.upper() + "-" + str(width)


_plans = {}


def planner(func):
    _plans[func.__name__.removeprefix("plan_")] = func
    return func


def query(name, data):
    if name in _plans:
        return _plans[name](*data)
    return None


def card(material, width, marks):
    if material == "silk" or width > 80:
        route = "cart"
    else:
        route = "bench"

    return {
        "route": route,
        "grade": "sale" if marks <= 1 else "remnant",
        "tag": tag(material, width),
        "pending": [],
    }


def slip(material, width, marks):
    info = card(material, width, marks)
    return [info["tag"], info["route"], info["grade"]]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts


def subsets(items):
    for n in range(len(items) + 1):
        for group in combinations(range(len(items)), n):
            yield list(group)


def winner(options):
    best = min(options, default=None)
    return best[-1] if best else None


@planner
def clean(length, defects):
    result = []
    pos = 0
    for a, b in sorted(defects):
        if pos < min(length, a):
            result.append([pos, min(length, a)])
        pos = max(pos, b)
    if pos < length:
        result.append([pos, length])
    return result


@planner
def plaid(length, defects, width, repeat, phase):
    starts = []
    for a, b in clean(length, defects):
        while True:
            a += (phase - a) % repeat
            if a + width > b:
                break
            starts.append(a)
            a += width
    return starts


@planner
def panel(grid):
    best = (0, None)
    for top in range(len(grid)):
        intact = [True] * len(grid[0])
        for bottom in range(top, len(grid)):
            left = 0
            for j, cell in enumerate(grid[bottom]):
                intact[j] &= cell == "."
                if not intact[j]:
                    left = j + 1
                else:
                    area = (j + 1 - left) * (bottom + 1 - top)
                    best = min(best, (-area, [top, left, bottom + 1, j + 1]))
    return best[1]


@planner
def seam(length, forbidden, minimum, maximum):
    paths = {0: []}
    for end in range(1, length + 1):
        if end != length and any(a <= end < b for a, b in forbidden):
            continue
        path = min((p for i, p in paths.items() if minimum <= end-i <= maximum),
                   key=lambda p: (len(p), p), default=None)
        if path is not None:
            paths[end] = path + [end]
    return paths[length][:-1] if length in paths else None


@planner
def bins(capacity, pieces, kerf):
    def pack(i, rolls):
        if i == len(pieces):
            yield len(rolls), [r[:] for r in rolls]
            return
        for r in rolls:
            if sum(pieces[j] for j in r) + pieces[i] + len(r)*kerf <= capacity:
                r.append(i)
                yield from pack(i+1, rolls)
                r.pop()
        if pieces[i] <= capacity:
            yield from pack(i+1, rolls + [[i]])
    return winner(pack(0, []))


@planner
def splice(target, overlap, stock):
    choices = []
    for ids in subsets(stock):
        length = sum(stock[i][0] for i in ids) - (len(ids)-1)*overlap
        if ids and length >= target:
            choices.append((sum(stock[i][1] for i in ids), length, len(ids), ids))
    return winner(choices)


@planner
def blades(initial, jobs, costs):
    def score(order):
        seq = [initial] + [jobs[i] for i in order]
        return [sum(costs[a][b] for a, b in zip(seq, seq[1:])), list(order)]
    return min(map(score, permutations(range(len(jobs)))))


@planner
def shares(supply, demands):
    @cache
    def allocate(i, left):
        if i == len(demands):
            return [], []
        options = []
        for n in range(max(0, left-sum(demands[i+1:])), min(demands[i], left)+1):
            fractions, counts = allocate(i+1, left-n)
            options.append((sorted(fractions + [-Fraction(n, demands[i])], reverse=True),
                            [n]+counts))
        return min(options)
    return allocate(0, min(supply, sum(demands)))[1]


@planner
def loom(jobs):
    options = []
    for ids in subsets(jobs):
        ids.sort(key=lambda i: jobs[i][0])
        if all(jobs[i][1] <= jobs[j][0] for i, j in zip(ids, ids[1:])):
            options.append((-sum(jobs[i][2] for i in ids), len(ids), ids))
    return winner(options)


@planner
def shade(edges, source, goal):
    graph = {}
    for a, b, d in edges:
        graph.setdefault(a, []).append((b, d))
        graph.setdefault(b, []).append((a, d))

    def paths(path, peak, total):
        if path[-1] == goal:
            yield peak, total, len(path), path
            return
        for b, d in graph.get(path[-1], []):
            if b not in path:
                yield from paths(path+[b], max(peak, d), total+d)
    return winner(paths([source], 0, 0))


@planner
def finish(durations, dependencies):
    graph = {i: [] for i in range(len(durations))}
    for i, j in dependencies:
        graph[j].append(i)
    result = list(durations)
    try:
        for i in TopologicalSorter(graph).static_order():
            result[i] += max((result[j] for j in graph[i]), default=0)
    except CycleError:
        return None
    return result

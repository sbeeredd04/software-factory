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
    bench_limit = 100 if material == "linen" else 80
    route = "cart" if material == "silk" or width > bench_limit else "bench"
    # The two 06 May cotton thresholds disagree only on two and three marks.
    if material == "cotton" and 2 <= marks <= 3:
        grade = None
    else:
        grade = "sale" if marks <= 1 else "remnant"

    return {
        "route": route,
        "grade": grade,
        "tag": tag(material, width),
        "pending": ["grade"] if grade is None else [],
    }


def manifest(rows):
    return [card(*row) for row in rows]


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


def consume(stock, receipts):
    """Apply only the first occurrence of each receipt ID across all rolls."""
    balances = dict(stock)
    seen = set()
    for receipt_id, code, amount in receipts:
        if receipt_id not in seen:
            balances[code] -= amount
            seen.add(receipt_id)
    return balances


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


@planner
def twins(front, back):
    def score(ids):
        diffs = [abs(x-back[i][0])+2*abs(y-back[i][1])
                 for (x, y), i in zip(front, ids)]
        return max(diffs, default=0), sum(diffs), list(ids)
    return winner(map(score, permutations(range(len(back)))))


@planner
def bath(capacity, tolerance, lots):
    options = []
    for ids in subsets(lots):
        colors = [lots[i][1] for i in ids]
        weight = sum(lots[i][0] for i in ids)
        if weight <= capacity and (not ids or max(colors)-min(colors) <= tolerance):
            options.append((-sum(lots[i][2] for i in ids), -weight, ids))
    return winner(options)


@planner
def portions(units, weights):
    total = sum(weights)
    counts = [units*w//total for w in weights]
    order = sorted(range(len(weights)), key=lambda i: -(units*weights[i] % total))
    for i in order[:units-sum(counts)]:
        counts[i] += 1
    return counts


@planner
def depot(deliveries):
    if deliveries:
        costs = [(sum(abs(x-y)*w for y, w in deliveries), x) for x, _ in deliveries]
        price, left = min(costs)
        return [left, max(x for cost, x in costs if cost == price), price]


@planner
def shrink(target, stages):
    for p, q, trim in reversed(stages):
        target = ((target+trim)*q+p-1)//p
    return target


@planner
def repairs(faults, patches):
    return winner((sum(patches[i][2] for i in ids), len(ids), ids)
                  for ids in subsets(patches)
                  if all(any(patches[i][0] <= x < patches[i][1] for i in ids)
                         for x in faults))


@planner
def carousel(size, bookings):
    loads = [0]*size
    for start, length, load in bookings:
        for i in range(length):
            loads[(start+i)%size] += load
    peak = max(loads)
    runs = []
    for i in range(size):
        n = 0
        while n < size and loads[(i+n)%size] == peak:
            n += 1
        runs.append((-n, i))
    n, i = min(runs)
    return [peak, i, -n]


@planner
def queue(head, requests):
    options = []
    for ids in permutations(range(len(requests))):
        x, t = head, 0
        for i in ids:
            y, due = requests[i]
            t += abs(y-x)
            x = y
            if t > due:
                break
        else:
            options.append((t, list(ids)))
    return winner(options)


@planner
def reconcile(planned, actual):
    @cache
    def match(i, j):
        if i == len(planned) or j == len(actual):
            return []
        if planned[i] == actual[j]:
            return [[i, j]] + match(i+1, j+1)
        return min(match(i+1, j), match(i, j+1), key=lambda p: (-len(p), p))
    return match(0, 0)


@planner
def recipe(orders, rules):
    raw = Counter()

    def expand(items, scale, path):
        for name, n in items:
            if not n:
                continue
            if name in path:
                return False
            if name not in rules:
                raw[name] += n*scale
            elif not expand(rules[name], n*scale, path | {name}):
                return False
        return True
    return dict(raw) if expand(orders, 1, set()) else None


@planner
def trolley(grid):
    start = next((r, line.index("S")) for r, line in enumerate(grid) if "S" in line)
    todo = [(0, 0, "", *start)]
    visited = set()
    while todo:
        cost, n, path, r, c = heappop(todo)
        if (r, c) in visited:
            continue
        visited.add((r, c))
        if grid[r][c] == "E":
            return [cost, path]
        for d, i, j in [("D", r+1, c), ("L", r, c-1), ("R", r, c+1), ("U", r-1, c)]:
            if 0 <= i < len(grid) and 0 <= j < len(grid[0]) and grid[i][j] != "#":
                cell = grid[i][j]
                price = int(cell) if cell.isdigit() else 0
                heappush(todo, (cost+price, n+1, path+d, i, j))


@planner
def folds(strip, cuts):
    for k in cuts:
        strip = [a+b for a, b in zip_longest(reversed(strip[:k]), strip[k:], fillvalue=0)]
    return list(strip)


@planner
def stencil(fabric, pattern):
    options = []
    for degrees in range(0, 360, 90):
        h, w = len(pattern), len(pattern[0])
        for i in range(len(fabric)-h+1):
            for j in range(len(fabric[0])-w+1):
                cost = sum(fabric[i+r][j+c] != pattern[r][c]
                           for r in range(h) for c in range(w))
                options.append([cost, degrees, i, j])
        pattern = list(zip(*pattern[::-1]))
    return min(options, default=None)


@planner
def dryer(jobs):
    def score(ids):
        wash = dry = total = 0
        for i in ids:
            a, b = jobs[i]
            wash += a
            dry = max(wash, dry) + b
            total += dry
        return [dry, total, list(ids)]
    return min(map(score, permutations(range(len(jobs)))))


@planner
def rush(jobs):
    def score(ids):
        t = penalty = 0
        for i in ids:
            release, duration, due, weight = jobs[i]
            t = max(t, release)+duration
            penalty += weight*max(0, t-due)
        return [penalty, t, list(ids)]
    return min(map(score, permutations(range(len(jobs)))))


@planner
def roster(limits, eligible):
    @cache
    def solve(i, previous, counts):
        if i == len(eligible):
            return sum(c*c for c in counts), []
        options = []
        for w in eligible[i]:
            if w != previous and counts[w] < limits[w]:
                updated = list(counts)
                updated[w] += 1
                tail = solve(i+1, w, tuple(updated))
                if tail is not None:
                    options.append((tail[0], [w]+tail[1]))
        return min(options, default=None)
    result = solve(0, None, (0,)*len(limits))
    return result[1] if result else None


@planner
def mixer(target, supplies):
    @cache
    def solve(i, red, blue):
        if i == len(supplies):
            return (0, 0, []) if red == blue == 0 else None
        r, b, cost, limit = supplies[i]
        options = []
        for n in range(limit+1):
            if n*r > red or n*b > blue:
                break
            tail = solve(i+1, red-n*r, blue-n*b)
            if tail is not None:
                options.append((cost*n+tail[0], n+tail[1], [n]+tail[2]))
        return min(options, default=None)
    result = solve(0, *target)
    return result[2] if result else None


@planner
def pipes(limits, edges):
    options = []
    for ids in combinations(range(len(edges)), len(limits)-1):
        degree = [0]*len(limits)
        groups = list(range(len(limits)))
        total = 0
        for i in ids:
            a, b, cost = edges[i]
            degree[a] += 1
            degree[b] += 1
            if degree[a] > limits[a] or degree[b] > limits[b] or groups[a] == groups[b]:
                break
            total += cost
            groups = [groups[a] if g == groups[b] else g for g in groups]
        else:
            options.append((total, list(ids)))
    return winner(options)


@planner
def plan_bundles(weights, count):
    if count == 0:
        return [] if not weights else None
    if count > len(weights):
        return None
    options = []
    for cuts in combinations(range(1, len(weights)), count-1):
        bounds = (0,)+cuts+(len(weights),)
        loads = [sum(weights[i:j]) for i, j in zip(bounds, bounds[1:])]
        options.append((max(loads), sum(x*x for x in loads), list(cuts)))
    return winner(options)


@planner
def stockroom(capacity, requests):
    @cache
    def solve(i, rack):
        if i == len(requests):
            return [0, []]
        code = requests[i]
        if code in rack:
            return solve(i+1, rack)
        options = []
        for evict in rack if len(rack) == capacity else [None]:
            count, codes = solve(i+1, (rack - {evict}) | {code})
            options.append([1+count, ([evict] if evict is not None else [])+codes])
        return min(options)
    return solve(0, frozenset())


@planner
def crane(stacks, target):
    if sorted("".join(stacks)) != sorted("".join(target)):
        return None
    todo = deque([(list(stacks), [])])
    seen = {tuple(stacks)}
    while todo:
        state, path = todo.popleft()
        if state == target:
            return path
        for i, stack in enumerate(state):
            if not stack:
                continue
            for j in range(len(state)):
                if i == j:
                    continue
                moved = state.copy()
                moved[i] = stack[:-1]
                moved[j] += stack[-1]
                if tuple(moved) not in seen:
                    seen.add(tuple(moved))
                    todo.append((moved, path+[[i, j]]))

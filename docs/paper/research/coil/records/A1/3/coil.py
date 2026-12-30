"""Roll workroom utilities. Functions accept plain Python values."""


from itertools import combinations, permutations, product, zip_longest
from fractions import Fraction
from functools import cache
from heapq import heappop, heappush
from collections import deque
from graphlib import TopologicalSorter, CycleError


def waste(length, cuts):
    return length - sum(cuts)


def charge(length, rate, minimum):
    return max(length * rate, minimum)


def bundles(length, size):
    return (length + size - 1) // size


def tag(material, width):
    return material.upper() + "-" + str(width)


_plans = {}


def query(name, data):
    plan = _plans.get(name)
    return plan(*data) if plan else None


def planner(fn):
    _plans[fn.__name__] = fn
    return fn


def card(material, width, marks):
    return {
        "route": "cart" if material == "silk" or width > 80 else "bench",
        "grade": "sale" if marks <= 1 else "remnant",
        "tag": tag(material, width),
        "pending": [],
    }


def slip(material, width, marks):
    roll = card(material, width, marks)
    return [roll["tag"], roll["route"], roll["grade"]]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts


def subsets(items):
    for n in range(len(items)+1):
        for group in combinations(range(len(items)), n):
            yield list(group)


@planner
def clean(length, defects):
    out = []
    cursor = 0
    for a,b in sorted(defects):
        if cursor < min(length,a):
            out.append([cursor,min(length,a)])
        cursor = max(cursor,b)
    if cursor < length:
        out.append([cursor,length])
    return out


@planner
def plaid(length, defects, width, repeat, phase):
    out = []
    for a,b in clean(length, defects):
        start = a + (phase-a)%repeat
        out.extend(range(start,b-width+1,bundles(width,repeat)*repeat))
    return out


@planner
def seam(length, forbidden, minimum, maximum):
    best = {0: []}
    for i in range(1,length+1):
        if i != length and any(a<=i<b for a,b in forbidden):
            continue
        options = [best[j]+[i] for j in range(i-maximum,i-minimum+1) if j in best]
        if options:
            best[i] = min(options,key=lambda x:(len(x),x))
    if length in best:
        return best[length][:-1]


@planner
def splice(target, overlap, stock):
    choices = []
    for group in subsets(stock):
        length = sum(stock[i][0] for i in group)-max(0,len(group)-1)*overlap
        if length >= target:
            choices.append((sum(stock[i][1] for i in group),length,len(group),group))
    if choices:
        return min(choices)[-1]


@planner
def blades(initial, jobs, costs):
    def score(order):
        types = [initial]+[jobs[i] for i in order]
        return [sum(costs[a][b] for a,b in zip(types,types[1:])),list(order)]
    return min(map(score, permutations(range(len(jobs)))))


@planner
def loom(jobs):
    options = []
    for group in subsets(jobs):
        group.sort(key=lambda i:jobs[i][0])
        if all(jobs[i][1]<=jobs[j][0] for i,j in zip(group,group[1:])):
            options.append((-sum(jobs[i][2] for i in group),len(group),group))
    return min(options)[-1]


@planner
def finish(durations, dependencies):
    parents = [[] for _ in durations]
    for i,j in dependencies:
        parents[j].append(i)
    times = [0]*len(durations)
    try:
        for i in TopologicalSorter(dict(enumerate(parents))).static_order():
            times[i] = durations[i]+max((times[j] for j in parents[i]),default=0)
    except CycleError:
        return None
    return times


@planner
def twins(front, back):
    def score(order):
        diff = [abs(w-back[i][0])+2*abs(s-back[i][1]) for (w,s),i in zip(front,order)]
        return max(diff,default=0),sum(diff),order
    return list(min(permutations(range(len(back))),key=score))


@planner
def bath(capacity, tolerance, lots):
    choices = [(0,0,[])]
    for group in subsets(lots):
        shades = [lots[i][1] for i in group]
        weight = sum(lots[i][0] for i in group)
        if group and weight<=capacity and max(shades)-min(shades)<=tolerance:
            choices.append((-sum(lots[i][2] for i in group),-weight,group))
    return min(choices)[-1]


@planner
def portions(units, weights):
    total = sum(weights)
    counts = [units*w//total for w in weights]
    order = sorted(range(len(weights)), key=lambda i: -(units*weights[i]%total))
    for i in order[:units-sum(counts)]:
        counts[i] += 1
    return counts


@planner
def depot(deliveries):
    if not deliveries:
        return None
    def cost(x):
        return sum(abs(x-y)*w for y,w in deliveries)
    scores = [(cost(x),x) for x,w in deliveries]
    value,left = min(scores)
    return [left,max(x for c,x in scores if c==value),value]


@planner
def shrink(target, stages):
    for p,q,trim in reversed(stages):
        target = bundles((target+trim)*q,p)
    return target


@planner
def repairs(faults, patches):
    options = []
    for group in subsets(patches):
        if all(any(patches[i][0]<=x<patches[i][1] for i in group) for x in faults):
            options.append((sum(patches[i][2] for i in group),len(group),group))
    if options:
        return min(options)[-1]


@planner
def carousel(size, bookings):
    loads = [0]*size
    for start,length,load in bookings:
        for i in range(length):
            loads[(start+i)%size] += load
    peak = max(loads)
    def run(i):
        return next((n for n in range(size) if loads[(i+n)%size]!=peak),size)
    start = max(range(size),key=run)
    return [peak,start,run(start)]


@planner
def folds(strip, cuts):
    for k in cuts:
        strip = [a+b for a,b in zip_longest(strip[:k][::-1],strip[k:],fillvalue=0)]
    return list(strip)

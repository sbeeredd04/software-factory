"""Roll workroom utilities. Functions accept plain Python values."""


from itertools import combinations, permutations, zip_longest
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
    bench_limit = 100 if material == "linen" else 80
    grade = "sale" if marks <= 1 else "remnant"
    if material == "cotton" and marks in (2, 3):
        grade = None
    return {
        "route": "cart" if material == "silk" or width > bench_limit else "bench",
        "grade": grade,
        "tag": tag(material, width),
        "pending": ["grade"] if grade is None else [],
    }


def manifest(rows):
    return [card(*row) for row in rows]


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


def consume(stock, receipts):
    balances = stock.copy()
    seen = set()
    for receipt_id, code, amount in receipts:
        if receipt_id not in seen:
            balances[code] -= amount
            seen.add(receipt_id)
    return balances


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
        options = [best[j]+[i] for j in range(max(0,i-maximum),i-minimum+1) if j in best]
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


@planner
def bins(capacity, pieces, kerf):
    best = None
    def pack(i, groups):
        nonlocal best
        if best is not None and len(groups)>len(best):
            return
        if i == len(pieces):
            if best is None or (len(groups),groups)<(len(best),best):
                best = groups
            return
        for j,g in enumerate(groups):
            if sum(pieces[k] for k in g)+kerf*len(g)+pieces[i]<=capacity:
                pack(i+1,groups[:j]+[g+[i]]+groups[j+1:])
        if pieces[i]<=capacity:
            pack(i+1,groups+[[i]])
    pack(0,[])
    return best


@planner
def shade(edges, source, goal):
    graph = {}
    for a,b,d in edges:
        graph.setdefault(a,[]).append((b,d))
        graph.setdefault(b,[]).append((a,d))
    heap = [(0,0,0,[source])]
    while heap:
        peak,total,hops,path = heappop(heap)
        if path[-1]==goal:
            return path
        for b,d in graph.get(path[-1],[]):
            if b not in path:
                heappush(heap,(max(peak,d),total+d,hops+1,path+[b]))


@planner
def shares(supply, demands):
    @cache
    def allocate(i,left):
        if i==len(demands):
            return (),[]
        options = []
        for n in range(max(0,left-sum(demands[i+1:])),min(left,demands[i])+1):
            fractions,rest = allocate(i+1,left-n)
            key = tuple(sorted((*fractions,-Fraction(n,demands[i])),reverse=True))
            options.append((key,[n]+rest))
        return min(options)
    return allocate(0,min(supply,sum(demands)))[1]


@planner
def queue(head, requests):
    options = []
    for order in permutations(range(len(requests))):
        pos,time = head,0
        for i in order:
            x,deadline = requests[i]
            time += abs(pos-x)
            pos = x
            if time>deadline:
                break
        else:
            options.append((time,list(order)))
    if options:
        return min(options)[1]


@planner
def reconcile(planned, actual):
    @cache
    def match(i,j):
        if i==len(planned) or j==len(actual):
            return []
        if planned[i]==actual[j]:
            return [[i,j]]+match(i+1,j+1)
        return min(match(i+1,j),match(i,j+1),key=lambda p:(-len(p),p))
    return match(0,0)


@planner
def recipe(orders, rules):
    counts = {}
    def expand(name,n,path):
        if not n:
            return True
        if name in path:
            return False
        if name not in rules:
            counts[name] = counts.get(name,0)+n
            return True
        return all(expand(x,n*q,path|{name}) for x,q in rules[name])
    if all(expand(x,n,set()) for x,n in orders):
        return counts


@planner
def trolley(grid):
    r,c = next((r,row.index("S")) for r,row in enumerate(grid) if "S" in row)
    heap = [(0,0,"",r,c)]
    seen = set()
    while heap:
        cost,n,path,r,c = heappop(heap)
        if (r,c) in seen:
            continue
        seen.add((r,c))
        if grid[r][c]=="E":
            return [cost,path]
        for d,i,j in [("D",r+1,c),("L",r,c-1),("R",r,c+1),("U",r-1,c)]:
            if 0<=i<len(grid) and 0<=j<len(grid[0]) and grid[i][j]!="#":
                ch = grid[i][j]
                heappush(heap,(cost+(int(ch) if ch.isdigit() else 0),n+1,path+d,i,j))


@planner
def panel(grid):
    best = None
    for top in range(len(grid)):
        good = [True]*len(grid[0])
        for bottom in range(top,len(grid)):
            left = 0
            for j,ch in enumerate(grid[bottom]):
                good[j] = good[j] and ch=="."
                if not good[j]:
                    left = j+1
                    continue
                choice = (-(bottom+1-top)*(j+1-left),[top,left,bottom+1,j+1])
                if best is None or choice<best:
                    best = choice
    return best and best[1]


@planner
def stencil(fabric, pattern):
    options = []
    for angle in range(0,360,90):
        for r in range(len(fabric)-len(pattern)+1):
            for c in range(len(fabric[0])-len(pattern[0])+1):
                cost = sum(ch!=fabric[r+i][c+j] for i,row in enumerate(pattern)
                           for j,ch in enumerate(row))
                options.append([cost,angle,r,c])
        pattern = list(zip(*pattern[::-1]))
    return min(options,default=None)


@planner
def dryer(jobs):
    def score(order):
        wash = dry = total = 0
        for i in order:
            wash += jobs[i][0]
            dry = max(wash,dry)+jobs[i][1]
            total += dry
        return [dry,total,list(order)]
    return min(map(score,permutations(range(len(jobs)))))


@planner
def rush(jobs):
    def score(order):
        penalty = end = 0
        for i in order:
            release,duration,due,weight = jobs[i]
            end = max(end,release)+duration
            penalty += weight*max(0,end-due)
        return [penalty,end,list(order)]
    return min(map(score,permutations(range(len(jobs)))))


@planner
def roster(limits, eligible):
    @cache
    def assign(i,prev,counts):
        if i==len(eligible):
            return sum(n*n for n in counts),[]
        options = []
        for w in eligible[i]:
            if w==prev or counts[w]>=limits[w]:
                continue
            new = list(counts)
            new[w] += 1
            tail = assign(i+1,w,tuple(new))
            if tail:
                options.append((tail[0],[w]+tail[1]))
        return min(options,default=None)
    best = assign(0,-1,(0,)*len(limits))
    return best and best[1]


@planner
def mixer(target, supplies):
    states = {(0,0):(0,0,[])}
    for red,blue,price,limit in supplies:
        new = {}
        for (r,b),(cost,count,order) in states.items():
            for n in range(limit+1):
                key = r+red*n,b+blue*n
                if key[0]>target[0] or key[1]>target[1]:
                    break
                choice = cost+n*price,count+n,order+[n]
                if key not in new or choice<new[key]:
                    new[key] = choice
        states = new
    best = states.get(tuple(target))
    return best and best[2]


@planner
def pipes(limits, edges):
    options = []
    for group in combinations(range(len(edges)),len(limits)-1):
        components = list(range(len(limits)))
        remaining = list(limits)
        cost = 0
        for i in group:
            a,b,price = edges[i]
            if components[a]==components[b] or not remaining[a] or not remaining[b]:
                break
            remaining[a] -= 1
            remaining[b] -= 1
            cost += price
            components = [components[a] if c==components[b] else c for c in components]
        else:
            options.append((cost,list(group)))
    if options:
        return min(options)[1]


def split_bundles(weights,count):
    if not count:
        return None if weights else []
    if count>len(weights):
        return None
    options = []
    for cuts in combinations(range(1,len(weights)),count-1):
        ends = (0,*cuts,len(weights))
        loads = [sum(weights[a:b]) for a,b in zip(ends,ends[1:])]
        options.append((max(loads),sum(x*x for x in loads),list(cuts)))
    return min(options)[2]


_plans["bundles"] = split_bundles


@planner
def stockroom(capacity, requests):
    @cache
    def visit(i,rack):
        if i==len(requests):
            return [0,[]]
        code = requests[i]
        if code in rack:
            return visit(i+1,rack)
        if len(rack)<capacity:
            cost,order = visit(i+1,rack|{code})
            return [cost+1,order]
        choices = []
        for old in rack:
            cost,order = visit(i+1,(rack-{old})|{code})
            choices.append([cost+1,[old]+order])
        return min(choices)
    return visit(0,frozenset())


@planner
def crane(stacks,target):
    if sorted("".join(stacks))!=sorted("".join(target)):
        return None
    todo = deque([(stacks,[])])
    seen = {tuple(stacks)}
    while todo:
        state,path = todo.popleft()
        if state==target:
            return path
        for i,j in permutations(range(len(state)),2):
            if not state[i]:
                continue
            new = state.copy()
            new[j] += new[i][-1]
            new[i] = new[i][:-1]
            if tuple(new) not in seen:
                seen.add(tuple(new))
                todo.append((new,path+[[i,j]]))

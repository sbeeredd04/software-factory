"""Roll workroom utilities. Functions accept plain Python values."""


from itertools import combinations, permutations, zip_longest
from functools import cache
from fractions import Fraction
from collections import deque
import heapq


def waste(length, cuts):
    return length - sum(cuts)


def charge(length, rate, minimum):
    return max(length * rate, minimum)


def bundles(length, size):
    return (length + size - 1) // size


def tag(material, width):
    return material.upper() + "-" + str(width)


def query(name, data):
    planner = PLANNERS.get(name)
    return planner(*data) if planner else None


def subsets(items):
    for count in range(len(items)+1):
        for indices in combinations(range(len(items)), count):
            yield list(indices)


def winner(scores):
    return min(scores, default=(None,))[-1]


def card(material, width, marks):
    route = "cart" if material == "silk" or width > 80 else "bench"
    fields = dict(route=route, grade="sale" if marks <= 1 else "remnant",
                  tag=tag(material, width))
    fields["pending"] = sorted(k for k, v in fields.items() if v is None)
    return fields


def slip(material, width, marks):
    record = card(material, width, marks)
    return [record[key] for key in ("tag", "route", "grade")]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts


def clean(length, defects):
    out = []
    pos = 0
    for a,b in sorted(defects)+[[length,length]]:
        if pos < min(length,a):
            out.append([pos,min(length,a)])
        pos = max(pos,b)
    return out


def plaid(length, defects, width, repeat, phase):
    result = []
    for a,b in clean(length,defects):
        x = a+(phase-a)%repeat
        while x+width <= b:
            result.append(x)
            x += width + (-width)%repeat
    return result


def seam(length, forbidden, minimum, maximum):
    dp = {length: []}
    for x in reversed(range(length)):
        if x and any(a<=x<b for a,b in forbidden):
            continue
        options = [[y]+tail for y,tail in dp.items() if minimum<=y-x<=maximum]
        if options:
            dp[x] = min(options,key=lambda z:(len(z),z))
    return dp[0][:-1] if 0 in dp else None


def splice(target, overlap, stock):
    def scores():
        for ids in subsets(stock):
            size = sum(stock[i][0] for i in ids)-(len(ids)-1)*overlap
            if ids and size>=target:
                yield sum(stock[i][1] for i in ids),size,len(ids),ids
    return winner(scores())


def portions(units,weights):
    total = sum(weights)
    out = [units*w//total for w in weights]
    order = sorted(range(len(weights)),key=lambda i: -(units*weights[i]%total))
    for i in order[:units-sum(out)]:
        out[i] += 1
    return out


def depot(deliveries):
    if deliveries:
        scores = [(sum(abs(x-y)*w for y,w in deliveries),x) for x,_ in deliveries]
        cost,x = min(scores)
        return [x,max(y for c,y in scores if c==cost),cost]


def shrink(target,stages):
    for p,q,t in reversed(stages):
        target = ((target+t)*q+p-1)//p
    return target


def repairs(faults,patches):
    return winner((sum(patches[i][2] for i in ids),len(ids),ids)
                  for ids in subsets(patches)
                  if all(any(patches[i][0]<=x<patches[i][1] for i in ids) for x in faults))


def folds(strip,cuts):
    for k in cuts:
        strip = [a+b for a,b in zip_longest(strip[:k][::-1],strip[k:],fillvalue=0)]
    return list(strip)


PLANNERS = {f.__name__:f for f in (clean,plaid,seam,splice,portions,depot,shrink,repairs,folds)}


def orders(items):
    return permutations(range(len(items)))


def blades(initial,jobs,costs):
    def score(order):
        current = initial
        cost = 0
        for i in order:
            cost += costs[current][jobs[i]]
            current = jobs[i]
        return [cost,list(order)]
    return min(map(score, orders(jobs)))


def twins(front,back):
    def score(order):
        diffs = [abs(w-back[j][0])+2*abs(s-back[j][1])
                 for (w,s),j in zip(front,order)]
        return max(diffs,default=0),sum(diffs),list(order)
    return winner(map(score,orders(back)))


def dryer(jobs):
    def score(order):
        wash = dry = total = 0
        for i in order:
            w,d = jobs[i]
            wash += w
            dry = max(dry,wash)+d
            total += dry
        return [dry,total,list(order)]
    return min(map(score,orders(jobs)))


def rush(jobs):
    def score(order):
        time = penalty = 0
        for i in order:
            r,d,due,w = jobs[i]
            time = max(time,r)+d
            penalty += w*max(0,time-due)
        return [penalty,time,list(order)]
    return min(map(score,orders(jobs)))


def queue(head,requests):
    def scores():
        for order in orders(requests):
            time = 0
            x = head
            for i in order:
                y,deadline = requests[i]
                time += abs(y-x)
                x = y
                if time > deadline:
                    break
            else:
                yield time,list(order)
    return winner(scores())


def bath(capacity,tolerance,lots):
    def scores():
        for ids in subsets(lots):
            shades = [lots[i][1] for i in ids]
            weight = sum(lots[i][0] for i in ids)
            if weight<=capacity and (not ids or max(shades)-min(shades)<=tolerance):
                yield -sum(lots[i][2] for i in ids),-weight,ids
    return winner(scores())


def loom(jobs):
    def scores():
        for ids in subsets(jobs):
            ids.sort(key=lambda i:jobs[i][0])
            if all(jobs[i][1]<=jobs[j][0] for i,j in zip(ids,ids[1:])):
                yield -sum(jobs[i][2] for i in ids),len(ids),ids
    return winner(scores())


def finish(durations,dependencies):
    done = {}
    while len(done)<len(durations):
        before = len(done)
        for j,d in enumerate(durations):
            parents = [i for i,k in dependencies if k==j]
            if all(i in done for i in parents):
                done[j] = d+max((done[i] for i in parents),default=0)
        if len(done)==before:
            return None
    return [done[i] for i in range(len(done))]


def split(weights,count):
    if not count:
        return None if weights else []
    def scores():
        for cuts in combinations(range(1,len(weights)),count-1):
            points = (0,)+cuts+(len(weights),)
            loads = [sum(weights[a:b]) for a,b in zip(points,points[1:])]
            yield max(loads),sum(x*x for x in loads),list(cuts)
    return winner(scores()) if weights and count<=len(weights) else None


def bins(capacity,pieces,kerf):
    options = []
    def pack(i,groups):
        if i==len(pieces):
            options.append((len(groups),groups))
            return
        if pieces[i]<=capacity:
            pack(i+1,groups+[[i]])
        for j,g in enumerate(groups):
            used = sum(pieces[k] for k in g)+len(g)*kerf
            if used+pieces[i]<=capacity:
                pack(i+1,groups[:j]+[g+[i]]+groups[j+1:])
    pack(0,[])
    return winner(options)


def carousel(size,bookings):
    load = [0]*size
    for start,length,w in bookings:
        for i in range(length):
            load[(start+i)%size] += w
    peak = max(load)
    def run(i):
        n = 0
        while n<size and load[(i+n)%size]==peak:
            n += 1
        return n
    start = max(range(size),key=run)
    return [peak,start,run(start)]


def reconcile(planned,actual):
    @cache
    def match(i,j):
        if i==len(planned) or j==len(actual):
            return []
        if planned[i]==actual[j]:
            return [[i,j]]+match(i+1,j+1)
        return min(match(i+1,j),match(i,j+1),key=lambda a:(-len(a),a))
    return match(0,0)


def shade(edges,source,goal):
    graph = {}
    for a,b,w in edges:
        graph.setdefault(a,[]).append((b,w))
        graph.setdefault(b,[]).append((a,w))
    def walk(path,peak,total):
        if path[-1]==goal:
            yield peak,total,len(path),path
            return
        for y,w in graph.get(path[-1],[]):
            if y not in path:
                yield from walk(path+[y],max(w,peak),total+w)
    return winner(walk([source],0,0))


def recipe(orders,rules):
    raw = {}
    def expand(name,n,path):
        if not n:
            return True
        if name in path:
            return False
        if name not in rules:
            raw[name] = raw.get(name,0)+n
            return True
        return all(expand(k,n*q,path|{name}) for k,q in rules[name])
    if all(expand(k,q,set()) for k,q in orders):
        return raw


PLANNERS.update({f.__name__:f for f in (blades,twins,dryer,rush,queue,bath,loom,
                                        finish,bins,carousel,reconcile,shade,recipe)})
PLANNERS["bundles"] = split

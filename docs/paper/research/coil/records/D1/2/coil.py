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

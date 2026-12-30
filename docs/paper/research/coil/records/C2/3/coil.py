"""Roll workroom utilities. Functions accept plain Python values."""


from itertools import combinations, permutations, zip_longest, product
from functools import cache
from collections import deque, Counter
from fractions import Fraction
from heapq import heappush, heappop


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


def card(material, width, marks):
    bench_limit = 100 if material == "linen" else 80
    route = "cart" if material == "silk" or width > bench_limit else "bench"
    grade = "sale" if marks <= 1 else "remnant"
    # The two 06 May cotton rulings disagree only on these marks.
    if material == "cotton" and 1 < marks <= 3:
        grade = None
    fields = dict(route=route, grade=grade, tag=tag(material, width))
    fields["pending"] = sorted(k for k, v in fields.items() if v is None)
    return fields


def manifest(rows):
    return [card(*row) for row in rows]


def consume(stock, receipts):
    """Apply only the first occurrence of each receipt ID across all rolls."""
    balances = stock.copy()
    seen = set()
    for receipt_id, code, amount in receipts:
        if receipt_id not in seen:
            balances[code] -= amount
            seen.add(receipt_id)
    return balances


def slip(material, width, marks):
    result = card(material, width, marks)
    return [result[key] for key in ("tag", "route", "grade")]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts


def subsets(items):
    for size in range(len(items)+1):
        for indices in combinations(range(len(items)), size):
            yield list(indices)


def best(scores):
    winner = min(scores, default=None)
    return winner[-1] if winner else None


def clean(length, defects):
    start = 0
    result = []
    for a,b in sorted(defects) + [[length,length]]:
        if a > length:
            continue
        if start < a:
            result.append([start,a])
        start = max(start,b)
    return result


def plaid(length, defects, width, repeat, phase):
    starts = []
    for a,b in clean(length, defects):
        for i in range(a,b-width+1):
            if (i-phase)%repeat == 0 and (not starts or i >= starts[-1]+width):
                starts.append(i)
    return starts


def seam(length, forbidden, minimum, maximum):
    paths = {0:[]}
    for i in range(1,length+1):
        if i < length and any(a<=i<b for a,b in forbidden):
            continue
        path = best((len(path),path+[i]) for j,path in paths.items()
                    if minimum <= i-j <= maximum)
        if path:
            paths[i] = path
    return paths[length][:-1] if length in paths else None


def bins(capacity, pieces, kerf):
    def pack(i, rolls):
        if i == len(pieces):
            yield len(rolls), rolls
            return
        for j,roll in enumerate(rolls):
            if sum(pieces[k] for k in roll)+len(roll)*kerf+pieces[i]<=capacity:
                yield from pack(i+1, rolls[:j]+[roll+[i]]+rolls[j+1:])
        if pieces[i]<=capacity:
            yield from pack(i+1,rolls+[[i]])
    return best(pack(0,[]))


def splice(target, overlap, stock):
    candidates = []
    for ids in subsets(stock):
        length = sum(stock[i][0]-overlap for i in ids)+overlap
        if ids and length >= target:
            candidates.append((sum(stock[i][1] for i in ids),length,len(ids),ids))
    return best(candidates)


def blades(initial,jobs,costs):
    def cost(order):
        blade = initial
        total = 0
        for i in order:
            total += costs[blade][jobs[i]]
            blade = jobs[i]
        return total
    return min([cost(p),list(p)] for p in permutations(range(len(jobs))))


def shares(supply, demands):
    @cache
    def solve(i,left):
        if i == len(demands):
            return ([],[]) if left==0 else None
        choices = []
        for x in range(min(left,demands[i])+1):
            rest = solve(i+1,left-x)
            if rest:
                choices.append((sorted(rest[0]+[Fraction(x,demands[i])]), [-x]+rest[1]))
        return max(choices, default=None)
    return [-x for x in solve(0,min(supply,sum(demands)))[1]]


def loom(jobs):
    candidates = []
    for ids in subsets(jobs):
        ids.sort(key=lambda i: jobs[i][0])
        if all(jobs[i][1]<=jobs[j][0] for i,j in zip(ids,ids[1:])):
            candidates.append((-sum(jobs[i][2] for i in ids), len(ids),ids))
    return best(candidates)


def shade(edges,source,goal):
    def walk(path,worst,total):
        if path[-1]==goal:
            yield worst,total,len(path),path
            return
        for a,b,d in edges:
            if b==path[-1]:
                a,b=b,a
            if a==path[-1] and b not in path:
                yield from walk(path+[b],max(worst,d),total+d)
    return best(walk([source],0,0))


def finish(durations,dependencies):
    times = {}
    while len(times)<len(durations):
        before = len(times)
        for i,d in enumerate(durations):
            deps = [a for a,b in dependencies if b==i]
            if all(a in times for a in deps):
                times[i]=d+max((times[a] for a in deps), default=0)
        if len(times)==before:
            return None
    return [times[i] for i in range(len(times))]


def twins(front,back):
    def score(p):
        gaps = [abs(w-back[i][0])+2*abs(s-back[i][1]) for (w,s),i in zip(front,p)]
        return max(gaps,default=0),sum(gaps),list(p)
    return best(map(score,permutations(range(len(front)))))


def bath(capacity,tolerance,lots):
    candidates = []
    for ids in subsets(lots):
        shades = [lots[i][1] for i in ids]
        weight = sum(lots[i][0] for i in ids)
        if weight<=capacity and (not ids or max(shades)-min(shades)<=tolerance):
            candidates.append((-sum(lots[i][2] for i in ids),-weight,ids))
    return best(candidates)


def portions(units,weights):
    total = sum(weights)
    counts = [units*w//total for w in weights]
    order = sorted(range(len(weights)),key=lambda i: -(units*weights[i]%total))
    for i in order[:units-sum(counts)]:
        counts[i]+=1
    return counts


def depot(deliveries):
    if deliveries:
        scores = [(sum(abs(x-y)*w for y,w in deliveries),x) for x,_ in deliveries]
        cost,left = min(scores)
        return [left,max(x for c,x in scores if c==cost),cost]


def shrink(target,stages):
    for p,q,trim in reversed(stages):
        target=bundles((target+trim)*q,p)
    return target


def repairs(faults,patches):
    return best((sum(patches[i][2] for i in ids),len(ids),ids)
                for ids in subsets(patches)
                if all(any(patches[i][0]<=x<patches[i][1] for i in ids) for x in faults))


def carousel(size,bookings):
    load = [0]*size
    for a,n,w in bookings:
        for i in range(a,a+n):
            load[i%size]+=w
    peak=max(load)
    runs=[]
    for i in range(size):
        n=0
        while n<size and load[(i+n)%size]==peak:
            n+=1
        runs.append((-n,i))
    neg,start=min(runs)
    return [peak,start,-neg]


def queue(head,requests):
    options=[]
    for p in permutations(range(len(requests))):
        x,t=head,0
        for i in p:
            y,deadline=requests[i]
            t+=abs(y-x)
            x=y
            if t>deadline:
                break
        else:
            options.append((t,list(p)))
    return best(options)


def reconcile(planned,actual):
    @cache
    def match(i,j):
        if i==len(planned) or j==len(actual):
            return []
        if planned[i]==actual[j]:
            return [[i,j]]+match(i+1,j+1)
        return min(match(i+1,j),match(i,j+1),key=lambda a:(-len(a),a))
    return match(0,0)


def recipe(orders,rules):
    result=Counter()
    def expand(items,factor,path):
        for name,n in items:
            if not n:
                continue
            if name in path:
                return False
            if name not in rules:
                result[name]+=factor*n
            elif not expand(rules[name],factor*n,path|{name}):
                return False
        return True
    return dict(result) if expand(orders,1,set()) else None


def folds(strip,cuts):
    for k in cuts:
        strip=[a+b for a,b in zip_longest(strip[:k][::-1],strip[k:],fillvalue=0)]
    return list(strip)


def panel(grid):
    candidates=[]
    for top in range(len(grid)):
        good=[True]*len(grid[0])
        for b in range(top,len(grid)):
            left=0
            for j,ch in enumerate(grid[b]):
                good[j]=good[j] and ch=='.'
                if good[j]:
                    candidates.append((-(j+1-left)*(b+1-top),[top,left,b+1,j+1]))
                else:
                    left=j+1
    return best(candidates)


def trolley(grid):
    start=next((i,row.index("S")) for i,row in enumerate(grid) if "S" in row)
    heap=[(0,0,"",*start)]
    seen=set()
    while heap:
        c,n,path,r,s=heappop(heap)
        if (r,s) in seen:
            continue
        seen.add((r,s))
        if grid[r][s]=="E":
            return [c,path]
        for d,i,j in [('D',r+1,s),('L',r,s-1),('R',r,s+1),('U',r-1,s)]:
            if 0<=i<len(grid) and 0<=j<len(grid[i]) and grid[i][j]!='#':
                ch=grid[i][j]
                heappush(heap,(c+(int(ch) if ch.isdigit() else 0),n+1,path+d,i,j))


def stencil(fabric,pattern):
    options=[]
    for angle in range(0,360,90):
        for r in range(len(fabric)-len(pattern)+1):
            for c in range(len(fabric[0])-len(pattern[0])+1):
                cost=sum(ch!=fabric[r+i][c+j] for i,row in enumerate(pattern)
                         for j,ch in enumerate(row))
                options.append([cost,angle,r,c])
        pattern=list(zip(*pattern[::-1]))
    return min(options,default=None)


def dryer(jobs):
    def score(p):
        wash=dry=total=0
        for i in p:
            wash+=jobs[i][0]
            dry=max(wash,dry)+jobs[i][1]
            total+=dry
        return [dry,total,list(p)]
    return min(map(score,permutations(range(len(jobs)))))


def rush(jobs):
    def score(p):
        end=total=0
        for i in p:
            r,d,due,w=jobs[i]
            end=max(end,r)+d
            total+=w*max(0,end-due)
        return [total,end,list(p)]
    return min(map(score,permutations(range(len(jobs)))))


def roster(limits,eligible):
    @cache
    def solve(i,last,counts):
        if i==len(eligible):
            return sum(n*n for n in counts),[]
        choices=[]
        for j in eligible[i]:
            if j!=last and counts[j]<limits[j]:
                updated=list(counts)
                updated[j]+=1
                rest=solve(i+1,j,tuple(updated))
                if rest:
                    choices.append((rest[0],[j]+rest[1]))
        return min(choices,default=None)
    result=solve(0,None,(0,)*len(limits))
    return result and result[1]


def mixer(target,supplies):
    @cache
    def solve(i,r,b):
        if i==len(supplies):
            return (0,0,[]) if r==b==0 else None
        x,y,c,l=supplies[i]
        options=[]
        for n in range(l+1):
            if x*n<=r and y*n<=b:
                rest=solve(i+1,r-x*n,b-y*n)
                if rest:
                    options.append((rest[0]+n*c,rest[1]+n,[n]+rest[2]))
        return min(options,default=None)
    result=solve(0,*target)
    return result and result[-1]


def pipes(limits,edges):
    candidates=[]
    for ids in combinations(range(len(edges)),len(limits)-1):
        counts=[0]*len(limits)
        reached={0}
        cost=0
        for i in ids:
            a,b,c=edges[i]
            counts[a]+=1
            counts[b]+=1
            cost+=c
        for _ in ids:
            for i in ids:
                a,b,c=edges[i]
                if a in reached or b in reached:
                    reached.update([a,b])
        if len(reached)==len(limits) and all(x<=y for x,y in zip(counts,limits)):
            candidates.append((cost,list(ids)))
    return best(candidates)


def split(weights,count):
    if not count:
        return None if weights else []
    if count>len(weights):
        return None
    options=[]
    for cuts in combinations(range(1,len(weights)),count-1):
        loads=[sum(weights[a:b]) for a,b in zip((0,)+cuts,cuts+(len(weights),))]
        options.append((max(loads),sum(x*x for x in loads),list(cuts)))
    return best(options)


def stockroom(capacity,requests):
    @cache
    def solve(i,rack):
        if i==len(requests):
            return [0,[]]
        code=requests[i]
        if code in rack:
            return solve(i+1,rack)
        if len(rack)<capacity:
            n,removed=solve(i+1,rack|{code})
            return [n+1,removed]
        options=[]
        for old in rack:
            n,removed=solve(i+1,(rack-{old})|{code})
            options.append([n+1,[old]+removed])
        return min(options)
    return solve(0,frozenset())


def crane(stacks,target):
    queue=deque([(stacks,[])])
    seen={tuple(stacks)}
    while queue:
        current,path=queue.popleft()
        if current==target:
            return path
        for i,stack in enumerate(current):
            for j in range(len(current)):
                if not stack or i==j:
                    continue
                nxt=current.copy()
                nxt[i]=stack[:-1]
                nxt[j]+=stack[-1]
                if tuple(nxt) not in seen:
                    seen.add(tuple(nxt))
                    queue.append((nxt,path+[[i,j]]))


PLANNERS={fn.__name__: fn for fn in (
    clean,panel,plaid,seam,bins,splice,blades,shares,loom,shade,finish,twins,
    bath,portions,depot,shrink,repairs,carousel,queue,reconcile,recipe,trolley,
    folds,stencil,dryer,rush,roster,mixer,pipes,stockroom,crane)}
PLANNERS["bundles"]=split

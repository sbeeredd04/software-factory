"""Reference simulation for workshop and room reports."""
from collections import Counter
from itertools import groupby
from random import Random


def workshop(rows):
    names = sorted({x[0] for x in rows})
    seated = {k:{} for k in names}
    waiting = {k:{} for k in names}
    joined, peak, first, left, skipped, deferred = [Counter() for _ in range(6)]
    demand = {k:set() for k in names}
    took = Counter()
    moved, failed, breaks = [], [], []
    longest = ignored = pressure = 0
    for i,(k,p,action) in enumerate(rows,1):
        seats,queue = seated[k],waiting[k]
        full = len(seats)==2
        if action=="+" and p not in seats and p not in queue:
            joined[k]+=1
            demand[k].add(p)
            if full:
                queue[p]=i
                deferred[k]+=1
            else:
                seats[p]=i
                took[k,p]+=1
        elif action=="-" and p in seats:
            del seats[p]
            left[k]+=1
            if queue:
                promoted=next(iter(queue))
                longest=max(longest,i-queue.pop(promoted))
                seats[promoted]=i
                took[k,promoted]+=1
                moved.append((i,k,promoted))
        elif action=="-" and p in queue:
            del queue[p]
            skipped[k]+=1
        else:
            failed.append((i,k,p))
            ignored+=action=="-"
        pressure+=len(queue)
        peak[k]=max(peak[k],len(queue))
        if len(seats)==2:
            first.setdefault(k,i)
        elif full:
            breaks.append((i,k))
    def summary(c):
        return [(k,c[k]) for k in names]
    def best(c):
        return min(summary(c),key=lambda z:(-z[1],z[0]),default=())
    reach=Counter(p for k in names for p in seated[k])
    return dict(
        seats=sorted((k,p) for k in names for p in seated[k]),
        queue=[(k,i,p) for k in names for i,p in enumerate(waiting[k],1)],
        full=[(k,) for k in names if len(seated[k])==2],moved=moved,joins=summary(joined),
        failed=failed,peak=summary(peak),first=summary(first),most=best(joined),
        total=2*len(names)-sum(reach.values()),left=summary(left),skipped=summary(skipped),
        longest=longest,holds=sorted((k,p,i) for k in names for p,i in waiting[k].items()),
        take=sorted((k,p,i) for k in names for p,i in seated[k].items()),
        alumni=sorted((k,p) for k,p in took if p not in seated[k]),
        repeat=sorted((k,p,v) for (k,p),v in took.items() if v>=2),pressure=pressure,
        demand=[(k,len(demand[k])) for k in names],ignored=ignored,breaks=breaks,
        reach=sorted(reach.items()),quiet=[(k,) for k in names if not any(x[1]==k for x in moved)],
        deferred=summary(deferred),age=sum(len(rows)-i for k in names for i in waiting[k].values()),
        busy=best(peak))


def room(rows):
    names=sorted({x[0] for x in rows})
    loads={}
    active={}
    start={}
    for k in names:
        start[k]=min(a for r,a,b,p in rows if k==r)
        span=range(start[k],max(b for r,a,b,p in rows if k==r))
        visits=[[p for r,a,b,p in rows if r==k and a<=t<b] for t in span]
        loads[k]=list(map(sum,visits))
        active[k]=list(map(len,visits))
    total=[sum(p for r,a,b,p in rows if a<=t<b) for t in range(100)]
    def per(f):
        return [(k,f(loads[k])) for k in names]
    def runs(fn,keep=bool,flat=False):
        for k in names:
            for v,g in groupby(enumerate(loads[k],start[k]),lambda z:fn(z[1])):
                points=list(g)
                if keep(v):
                    yield (k,points[0][0],points[-1][0]+1)+((v,) if flat else ())
    gaps=list(runs(lambda x:x==0))
    crowds=list(runs(lambda x:x>5))
    merge=list(runs(bool))
    return dict(
        load=per(sum), peak=per(max),
        first=[(k,start[k]+v.index(max(v))) for k,v in loads.items()],
        last=[(k,start[k]+len(v)-1-v[::-1].index(max(v))) for k,v in loads.items()],
        busy=per(lambda v:sum(map(bool,v))),gaps=gaps,crowds=crowds,
        empty=sum(b-a for k,a,b in gaps),
        excess=sum(max(x-5,0) for v in loads.values() for x in v),
        worst=min(per(max),key=lambda z:(-z[1],z[0]),default=()),
        flat=list(runs(int,lambda x:True,True)),
        long=[(k,max(b-a for r,a,b in merge if r==k)) for k in names],
        avg=per(lambda v:sum(v)//len(v)),jumps=per(lambda v:sum(x<y for x,y in zip(v,v[1:]))),
        merge=merge, over=[(k,sum(x>=2 for x in active[k])) for k in names],
        all=max(total), soon=total.index(max(total)),
        shared=sum(len({r for r,a,b,p in rows if a<=t<b})>=2 for t in range(100)),
        open=[(k,start[k],start[k]+len(loads[k])) for k in names],
        calm=[(k,) for k in names if max(loads[k])<=5],single=per(lambda v:v.count(1)),
        long_gap=max((b-a for k,a,b in gaps),default=0),
        edges=[(k,v[0],v[-1]) for k,v in loads.items()],
        median=per(lambda v:sorted(v)[(len(v)-1)//2]),
        cross=[(k,sum(r==k for r,a,b in crowds)) for k in names])


def cases():
    rng=Random(491)
    workshops=[[],[("z","p","-")],
               [("z",x[0],x[1]) for x in "a+ b+ c+ d+ c- c+ a- a+ d- b- b+ c-".split()]]
    rooms=[[],[("b",98,100,1)],[("x",1,3,5),("x",3,4,5),("x",7,9,7),("y",2,9,1)]]
    for n in (2,3,4,5,6,7,8,9,13,15,21,35,49,71,100):
        workshops.append([(rng.choice("xxy"),rng.choice("abcde"),rng.choice("++-")) for _ in range(n)])
        rooms.append([(rng.choice("abc"),s,s+rng.randint(1,9),rng.randint(1,8))
                      for s in (rng.randrange(35) for i in range(n))])
    for f,inputs in ((workshop,workshops),(room,rooms)):
        for arg in inputs:
            for key,value in f(arg).items():
                yield f.__name__+"_"+key,arg,value

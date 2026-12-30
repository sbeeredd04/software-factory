"""Small independent graph traces. Enumerate simple paths to grade all tie choices."""
from collections import Counter, defaultdict
from itertools import permutations
from random import Random


def paths(nodes, arcs):
    found=defaultdict(list)
    def extend(route,total,peak):
        u=route[-1]
        for v in nodes:
            if v not in route and (u,v) in arcs:
                cost=arcs[u,v]
                value=total+cost
                high=max(peak,cost)
                found[route[0],v].append((value,route+(v,),high))
                extend(route+(v,),value,high)
    for k in nodes:
        extend((k,),0,0)
    return {pair:sorted(options) for pair,options in found.items()}


def distances(graph):
    return {pair:options[0][0] for pair,options in graph.items()}


def diff(old,new):
    shared=old.keys()&new.keys()
    return (len(new.keys()-old.keys()),len(old.keys()-new.keys()),
            sum(new[p]<old[p] for p in shared),sum(new[p]>old[p] for p in shared))


def summaries(events):
    nodes=sorted({x for u,v,w in events for x in (u,v)})
    arcs,changes,old={},[],{}
    for i,(u,v,w) in enumerate(events):
        if w:
            arcs[u,v]=w
        else:
            arcs.pop((u,v),None)
        new=distances(paths(nodes,arcs))
        stats=diff(old,new)
        if any(stats):
            changes.append((i,*stats))
        old=new
    yield "changes",tuple(changes)
    g=paths(nodes,arcs)
    d=distances(g)
    all_d=tuple((a,b,d[a,b]) for a,b in sorted(d))
    yield "distances",(all_d,len(nodes)*(len(nodes)-1)-len(d),max(all_d,key=lambda t:t[2],default=()))
    routes,discounts,trucks,usage=[],[],[],defaultdict(list)
    for u,v in sorted(g):
        options=g[u,v]
        cost,path,_=options[0]
        routes.append((u,v,path,sum(value==cost for value,_,_ in options)))
        saved=min(total-peak for total,seq,peak in options)
        discounts.append((u,v,saved,cost-saved))
        trucks.append((u,v,*min((peak,len(seq)-1) for total,seq,peak in options)))
        for edge in zip(path,path[1:]):
            usage[edge].append((u,v))
    yield "itineraries",tuple(routes)
    yield "coupon",tuple(discounts)
    yield "trucks",tuple(trucks)
    yield "reuse",tuple(sorted(((a,b,len(pairs),tuple(pairs)) for (a,b),pairs in usage.items()),
                               key=lambda r:(-r[2],r[0],r[1])))
    zones,hubs,circuits,failures=[],[],[],[]
    for u in nodes:
        buddies=[v for v in nodes if (u,v) in d and (v,u) in d]
        group=tuple(sorted([u]+buddies))
        if u==group[0]:
            zones.append(group)
        prices=[d[u,v]+d[v,u] for v in buddies]
        hubs.append((u,len(prices),sum(prices),max(prices,default=0)))
        tour=min(((arcs[u,v]+d[v,u],(u,)+g[v,u][0][1]) for v in buddies if (u,v) in arcs),
                 default=(0,()))
        circuits.append((u,*tour))
        new=distances(paths([v for v in nodes if v!=u],arcs))
        original={k:t for k,t in d.items() if u not in k}
        _,lost,_,higher=diff(original,new)
        failures.append((u,lost,higher))
    ids={v:z[0] for z in zones for v in z}
    edges={(ids[u],ids[v]) for u,v in arcs if ids[u]!=ids[v]}
    sinks=tuple(sorted(set(ids.values())-{u for u,v in edges}))
    yield "zones",(tuple(zones),tuple(sorted(edges)),sinks)
    yield "hubs",tuple(sorted(hubs,key=lambda t:(-t[1],t[2],t[0])))
    yield "circuits",tuple(circuits)
    yield "failures",tuple(sorted(failures,key=lambda t:(-t[1],-t[2],t[0])))
    critical,detours=[],[]
    for pair in sorted(arcs):
        sub=paths(nodes,{edge:wt for edge,wt in arcs.items() if edge!=pair})
        ds=distances(sub)
        lost=len(d)-len(ds)
        increase=sum(cost-d[k] for k,cost in ds.items())
        if lost or increase:
            critical.append((*pair,lost,increase))
        if pair in sub:
            detours.append((*pair,ds[pair]-arcs[pair],sub[pair][0][1]))
    yield "critical",tuple(critical)
    yield "detours",tuple(detours)
    forest=[{u} for u in nodes]
    selected=[]
    for w,u,v in sorted((w,min(u,v),max(u,v)) for (u,v),w in arcs.items()):
        first=next(c for c in forest if u in c)
        other=next(c for c in forest if v in c)
        if first!=other:
            selected.append((u,v,w))
            first.update(other)
            forest.remove(other)
    yield "forest",(tuple(selected),sum(w for u,v,w in selected),tuple(sorted(tuple(sorted(g)) for g in forest)))
    left,layers=set(nodes),[]
    while batch:=left-{v for u,v in arcs if u in left}:
        layers.append(tuple(sorted(batch)))
        left-=batch
    yield "levels",(tuple(layers),tuple(sorted(left)),tuple(u for u,cost,path in circuits if cost))
    cycles=[]
    for u,v,w in permutations(nodes,3):
        edges=((u,v),(v,w),(w,u))
        if u<min(v,w) and all(e in arcs for e in edges):
            cycles.append(((u,v,w),sum(arcs[e] for e in edges)))
    hits=Counter(k for seq,c in cycles for k in seq)
    yield "exchange",(tuple(cycles),tuple((u,hits[u]) for u in nodes))
    left,choices=set(nodes),[]
    while left:
        covers={u:sorted(v for v in left if u==v or d.get((u,v),6)<=5) for u in nodes}
        winner=max(nodes,key=lambda u:len(covers[u]))
        choices.append((winner,tuple(covers[winner])))
        left.difference_update(covers[winner])
    yield "coverage",tuple(choices)


def cases():
    rng=Random(63)
    data=[[],[("z","a",2)],[("a","b",3),("a","b",0)],
          [("a","b",1),("a","c",1),("c","d",1),("b","d",1),("a","d",2)],
          [("b","a",2),("a","b",3),("b","c",1),("c","a",1),("c","d",2),("a","b",2)],
          [(a,b,1) for a,b in permutations("abcd",2)]]
    for n in range(2,8):
        options=list(permutations("abcdefg"[:n],2))
        for length in (n,n+3,2*n+2,3*n+1):
            data.append([(*rng.choice(options),rng.randrange(8)) for _ in range(length)])
    for rows in data:
        for key,value in summaries(rows):
            yield "dispatch_"+key,rows,value

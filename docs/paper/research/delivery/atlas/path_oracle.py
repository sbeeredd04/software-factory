"""Reference answers for address prefixes and visits."""
from collections import Counter
from itertools import combinations


def fixtures():
    return [['a'],['z/z'],['a','a'],['a','ab','a/b','a/b/c','a/bc'],['a/b','x/b','b','c/b'],
            ['a/b/c/d','a/b/c','a/b','a'],['a/z','b/y','a/y','b/z'],['a/b/a/b','b/a','a/b','a/b/a'],
            ['ii','f','z','a','c','j'],['z/b','z/c','z/a','z/d','z/e'],['d/c','c/d','c/c','d/d','d/d'],
            ['a/b','a/b','a/c','b','b','b'],['abc/xyz','a/xyz/y','ab/y','a/x/y','a/x','a/x'],
            ['w/s/t','w/s/q','w/j/r','u/b/v','x','w','w/s','u/b','u/b','v/b/v'],
            ['k/k','k/k/k','k/k/k/k','k','k','k/k','k/k/k/k','k/k/k/k']]


def reference(a):
    def chain(s):
        parts=s.split('/')
        return ['/'.join(parts[:i+1]) for i in range(len(parts))]
    def dep(s):
        return len(chain(s))
    def parent(s):
        return s.rpartition('/')[0]
    def leaf(s):
        return s.split('/')[-1]
    def lca(x,y):
        return max(set(chain(x))&set(chain(y)),key=len,default='')
    def dist(x,y):
        return len(set(chain(x))^set(chain(y)))
    n=sorted({y for x in a for y in chain(x)})
    kids={x:[y for y in n if parent(y)==x] for x in n+['']}
    sub={x:[y for y in n if x in chain(y)] for x in n}
    v={x:[i for i,y in enumerate(a) if y in sub[x]] for x in n}
    tips=[x for x in n if not kids[x]]
    pairs=list(combinations(range(len(a)),2))
    stems={x.split('/')[0] for x in a}
    pieces=[p for x in a for p in x.split('/')]
    return dict(
        path_diameter=max(dist(x,y) for x in a for y in a),
        path_bridges={x:len(v[x])*(len(a)-len(v[x])) for x in n},
        path_leaves=tips,
        path_level={dep(x):[y for y in n if dep(x)==dep(y)] for x in n},
        path_trip=dep(a[0])+dep(a[-1])+sum(dist(x,y) for x,y in zip(a,a[1:])),
        path_shared=max((x for x in n if len(v[x])==len(a)),key=len,default=""),
        path_parents={x:parent(x) for x in n},
        path_crowded=[x for x in n if len(v[x])>2],
        path_degree=dict(Counter(len(kids[x]) for x in n)),
        path_seen=list(dict.fromkeys(y for x in a for y in chain(x))),
        path_depths=list(map(dep,a)),
        path_root_load={x:len(v[x]) for x in stems},
        path_step_up=[len(set(chain(x))-set(chain(y))) for x,y in zip(a,a[1:])],
        path_internal=[x for x in n if x in a and kids[x]],
        path_toll=min(sum(dist(x,y) for y in a) for x in n),
        path_buds=[x for x in n if len(kids[x])==1],
        path_unique=sorted(set(a)),
        path_common_pairs=sum(len(set(chain(a[i]))&set(chain(a[j])))>=2 for i,j in pairs),
        path_balance={x:max(len(v[y]) for y in kids[x])-min(len(v[y]) for y in kids[x]) for x in n if len(kids[x])>=2},
        path_segments=dict(Counter(pieces)),
        path_endings=sorted(x for x,c in Counter(map(leaf,set(a))).items() if c>=2),
        path_width=max(Counter(map(dep,n)).values()),
        path_fanout=max(n,key=lambda x:len(kids[x])),
        path_savings=sum(map(dep,a))-len(n),
        path_stops=[x for x in n if x in a and not set(chain(x)[:-1])&set(a)],
        path_deep=[x for x in n if dep(x)==max(map(dep,n))],
        path_node_count=len(n),
        path_reverse=["/".join(reversed(x.split("/"))) for x in a],
        path_repeat=[i for i,x in enumerate(a) if x in a[:i]],
        path_lca=[lca(x,y) for x,y in zip(a,a[1:])],
        path_solo=[x for x in n if len(v[x])==1],
        path_pivots=[x for x in n if x in a and len(kids[x])>=2],
        path_cache=[sum(v[x][0]==i for x in chain(y)) for i,y in enumerate(a)],
        path_distance=[dist(x,y) for x,y in zip(a,a[1:])],
        path_closest=list(min(pairs,key=lambda p:dist(a[p[0]],a[p[1]]))) if pairs else None,
        path_children={x:kids[x] for x in n},
        path_forks=sum(len(kids[x])>1 for x in n),
        path_tall={x:max(dep(y) for y in sub[x])-dep(x) for x in n},
        path_routes={x:[y for y in tips if y in sub[x]] for x in stems},
        path_jumps=[i for i in range(1,len(a)) if chain(a[i])[0]!=chain(a[i-1])[0]],
        path_min_tour=2*len(n)-max(map(dep,n)),
        path_pairs=sum(a[i] in chain(a[j])[:-1] or a[j] in chain(a[i])[:-1] for i,j in pairs),
        path_avoided=[x for x in n if x not in a],
        path_chains={x:chain(x) for x in set(a)},
        path_popular=min(a,key=lambda x:(-a.count(x),x)),
        path_count=len(a),
        path_refcounts={x:len(v[x]) for x in n},
        path_groups=len(stems),
        path_indices=v,
        path_weighted=sum(dep(x)*len(v[x]) for x in n),
    )

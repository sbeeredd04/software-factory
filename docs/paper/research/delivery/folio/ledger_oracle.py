"""Independent expected results for the original and revised public interfaces."""
from collections import Counter
from itertools import groupby


def fixtures():
    return [[], [("A","x",0)], [("X","x",4)], [("D","r",-3)],
            [("A","x",2),("B","x",2),("A","y",-2),("B","x",-4),("B","z",9)],
            [("A","x",1),("A","x",1),("A","x",0),("A","y",2),("B","z",3)],
            [("D","q",-3),("B","Z",-2),("D","q",5),("D","a",-4),("B","Z",3)],
            [("AB","t",3),("a","Z",0),("AB","T",-1),("a","T",-5),("a","Z",5),("B","y",0)],
            [("p","R",3),("q","T",-3),("p","R",2),("q","T",-1),("p","R",-1)],
            [("e","m",0),("d","m",0),("c","m",0),("b","a",0),("b","b",0)]]


def core(rows):
    return dict(dues={b:sum(n for k,_,n in rows if k==b) for b,_,_ in rows},
                journal=[(r,n) for _,r,n in rows])


def settle(rows):
    surviving=[]
    for b,r,n in rows:
        if n is not None:
            surviving.append((b,r,n))
            continue
        for i in range(len(surviving)-1,-1,-1):
            k,t,v=surviving[i]
            if (k,t)==(b,r) and v>0:
                del surviving[i]
                break
    return surviving


def later():
    a=("X","t",None)
    b=("Y","t",None)
    c=("X","s",None)
    x=("X","t",7)
    y=("Y","t",9)
    z=("X","s",5)
    tests=[[],[a],[a,x],[x,a],[x,y,a,b],[x,z,c,a],[x,x,x,a,a],[x,y,x,a,b],
           [x,("X","t",0),("X","t",-2),a],[a,y,b,x,x,c,z,b,a],
           [x,("X","t",18),z,a],[x,a,a,x,y,z,c,b],
           [("X","T",9),("x","t",5),a],[x,y,("X","t",-7),a,b],
           [x,y,z,a,b,c,x,z,x,a],[("X","t",-2),a,("Y","t",0),b]]
    for rows in fixtures()+tests:
        ok=settle(rows)
        yield rows,dict(cleared=ok,**core(ok))


def reference(rows):
    branch_net = core(rows)["dues"]
    amounts = [n for _,_,n in rows]
    refs = {r:[n for _,ref,n in rows if ref==r] for _,r,_ in rows}
    branches = {b:{r for k,r,_ in rows if k==b} for b in branch_net}
    net = {(b,r):sum(v for k,t,v in rows if (b,r)==(k,t)) for b,r,_ in rows}
    crossings = {b:[] for b in branch_net}
    last = dict.fromkeys(branch_net,-1)
    running = Counter()
    for i,(b,r,n) in enumerate(rows):
        if running[b]*(running[b]+n)<0:
            crossings[b].append(i)
        running[b]+=n
        if running[b]==0:
            last[b]=i
    a=[sum(amounts[:i+1]) for i in range(len(rows))]
    return dict(
        fee_crossings=crossings,
        fee_max_block=max((a[j]-start for j in range(len(a)) for start in [0]+a[:j]), default=0),
        fee_last_clear=last,
        fee_spread={r:max(v)-min(v) for r,v in refs.items()},
        fee_credits=-sum(v for v in amounts if v<0),fee_pair=net,
        fee_switches=[i for i in range(1,len(rows)) if rows[i-1][0]!=rows[i][0]],
        fee_runs=[(b,sum(v for _,_,v in g)) for b,g in groupby(rows,key=lambda t:t[0])],
        fee_high=max(amounts,default=None),
        fee_common=sorted(set.intersection(*branches.values())) if rows else [],
        fee_first={b:r for b,r,_ in reversed(rows)},fee_repeat=[i for i,r in enumerate(rows) if r in rows[:i]],
        fee_net=sum(amounts),fee_rank=sorted(branch_net,key=lambda b:(-branch_net[b],b)),
        fee_counts=dict(Counter(amounts)),fee_flat=[r for b,r,n in rows if n==0],
        fee_large=[row for row in rows if abs(row[2])>=3],fee_open=sorted(k for k,v in net.items() if v>0),
        fee_exposure=sum(max(0,v) for v in branch_net.values()),fee_balances=a,fee_min_prefix=min([0]+a),
        fee_peak=a.index(max(a)) if a else -1,fee_mirror=rows[::-1],fee_daily=refs,
        fee_polarity=[(n>0)-(n<0) for n in amounts],fee_unique=list(dict.fromkeys(rows)),
        fee_reversed=[i for i,(b,r,n) in enumerate(rows) if n and (b,r,-n) in rows[:i]],
        fee_total=len(rows),fee_branches=sorted(branch_net),
        fee_heaviest=max(rows,key=lambda t:abs(t[2]),default=None),fee_refs=len(refs),
        fee_last={r:b for b,r,_ in rows},fee_touched={b:sorted(v) for b,v in branches.items()},
        fee_positive=sum(v for v in amounts if v>0),fee_zero=amounts.count(0),
        fee_is_sorted=amounts==sorted(amounts),fee_unpaid=sorted(b for b,n in branch_net.items() if n>0),
        fee_amounts=amounts,fee_single=sorted(r for r,v in refs.items() if len(v)==1),
        fee_equal=not any(branch_net.values()))

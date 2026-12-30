"""Reference answers by enumerating all small blocks and subsets."""
from itertools import combinations, groupby
from math import gcd, prod
from statistics import median_low, median_high


def fixtures():
    return [[0],[2],[-1],[1,-1],[0,0],[5,3,1],[8,8,8,8],[-8,-1,-5,-3],
            [2,1,2,-1,0],[0,1,2,3,4,5,6,7,8],[-1,2,-3,4,-5,6,-7,8],
            [3,3,-6,0,1,1,0,-1],[-2,5,4,-1,4,5,-2],[1,1,-3,3,-3,3,1,1],
            [8,-8,0,0,2,-4,6,8,-3],[5,0,-1,-1,2,2,-3,4]]


def reference(a):
    ix=list(range(len(a)))
    p=[sum(a[:i+1]) for i in ix]
    blocks=[([i,j],a[i:j]) for i in ix for j in range(i+1,len(a)+1)]
    sets=[(list(seq),[a[i] for i in seq]) for k in ix+[len(ix)] for seq in combinations(ix,k)]
    def longest(ok):
        return min((s for s,v in sets if ok(v)),key=lambda s:(-len(s),s))
    def best(fn):
        return max(blocks,key=lambda b:fn(b[1]))[0]
    runs=[list(r) for _,r in groupby(a)]
    peaks=[i for i in ix[1:-1] if a[i-1]<a[i]>a[i+1]]
    pairs=[(i,j) for i,j in combinations(ix,2)]
    return dict(
        load_pack=min(sets,key=lambda s:(-(sum(s[1]) if sum(s[1])<=10 else -100),s[0]))[0],
        load_pal=best(lambda v:len(v) if v==v[::-1] else 0),
        load_inversions=sum(a[i]>a[j] for i,j in pairs),
        load_rises=longest(lambda v:sorted(set(v))==v),
        load_total=sum(a),
        load_segments=sum(sum(v)==0 for _,v in blocks),
        load_drawdown=max([0]+[p[i]-p[j] for i,j in pairs]),
        load_near=best(lambda v:-abs(sum(v)-3)),
        load_balance=-min([0]+p),
        load_peak_ids=peaks,
        load_flat=best(lambda v:len(v) if len(set(v))==1 else 0),
        load_reverse_pairs=[[i,j] for i,j in pairs if a[i]+a[j]==0],
        load_mode=min(a,key=lambda x:(-a.count(x),x)),
        load_positive_subsets=sum(sum(v)>0 for _,v in sets),
        load_gcd=gcd(*a),
        load_cost=min(sum(abs(x-y) for y in a) for x in a),
        load_unique=best(lambda v:len(v) if len(v)==len(set(v)) else 0),
        load_unload=-sum(v for v in a if v<0),
        load_shifts=min(a[i:]+a[:i] for i in ix),
        load_spikes=sum(a[i]-max(a[i-1],a[i+1]) for i in peaks),
        load_median_path=[median_low(a[:i+1]) for i in ix],
        load_close_pairs=sum(abs(p[i]-p[j])<=2 for i,j in pairs),
        load_highest=p.index(max(p)),
        load_zero_sets=sum(bool(v) and sum(v)==0 for _,v in sets),
        load_late=[next((j for j in ix if j>i and a[j]>a[i]),-1) for i in ix],
        load_odd=sorted(v for v in set(a) if a.count(v)%2),
        load_median=median_high(a),
        load_below=max((b for b,v in blocks if sum(v)<0),key=lambda b:b[1]-b[0],default=None),
        load_movement=sum(abs(x-y) for x,y in zip(a,a[1:])),
        load_levels=p,
        load_alternating=longest(lambda v:all(x*y<0 for x,y in zip(v,v[1:]))),
        load_best_product=best(prod),
        load_pairs=sum(a[i]==a[j] for i,j in pairs),
        load_plateaus=[(r[0],len(r)) for r in runs],
        load_neg_peak=min(p),
        load_extremes=best(lambda v:len(v) if max(v)-min(v)<=3 else 0),
        load_center=[i for i in ix if sum(a[:i])==sum(a[i+1:])],
        load_risk=max(p)-min(p),
        load_distinct=len(set(p)),
        load_deposit=sum(v for v in a if v>0),
        load_abs_sort=sorted(ix,key=lambda i:abs(a[i])),
        load_sign_flips=sum(x*y<0 for x,y in zip(p,p[1:])),
        load_best=max(sum(v) for _,v in blocks),
        load_split=[i for i in ix[1:] if abs(2*p[i-1]-sum(a))==min(abs(2*x-sum(a)) for x in p[:-1])],
        load_near_zero=min(abs(sum(v)) for s,v in sets if s),
        load_runs=len(runs),
        load_low_points=[i for i in ix if not i or p[i]<min(p[:i])],
        load_histogram={v:[i for i in ix if p[i]==v] for v in set(p)},
        load_triple=sum(len(v)==3 and sum(v)==6 for s,v in sets),
        load_waste=min(abs(sum(a)-2*sum(v)) for s,v in sets),
    )

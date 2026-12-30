"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import itertools
import json
import sys

NEW = ("pick_sheet","box_labels","harvest_sum")


def exact(x, y):
    if type(x) is not type(y):
        return False
    if isinstance(y, (list, tuple)):
        return len(x)==len(y) and all(exact(a,b) for a,b in zip(x,y))
    if isinstance(y, dict):
        return x.keys()==y.keys() and all(exact(x[k],v) for k,v in y.items())
    return x==y


def passed(mod, name, args, result):
    try:
        copied = copy.deepcopy(args)
        return exact(getattr(mod,name)(*copied), result) and exact(copied,args)
    except Exception:
        return False


def lot_cases():
    moves = list(itertools.product(["fig","plum","pear"], [-2,0,1,3]))
    histories = [[]]+[list(h) for h in itertools.product(moves,repeat=2)]
    histories += [[(a,3),(b,2),(a,-3),(c,3),(a,4)] for a,b,c in itertools.permutations(("fig","plum","pear"))]
    histories += [[("fig",3),("fig",-4),("plum",3),("fig",1),("pear",4),("fig",3)]]
    for events in histories:
        stock, since = {}, {}
        for i,(lot,delta) in enumerate(events,1):
            before=stock.get(lot,0)
            if before==0 and delta>0:
                since[lot]=i
            stock[lot]=max(before+delta,0)
        for n in (1,2,3):
            ready=sorted(k for k in stock if stock[k]>=n)
            for holds in ([],["pear","pear","lime"]):
                chosen=[(k,v,since[k]) for k,v in stock.items() if v>n and k not in holds]
                chosen.sort(key=lambda x:x[2])
                labels=[f"{i}:{k}/{v}" for k,v,i in chosen]
                total=(sum(v for _,v,_ in chosen), [i for _,_,i in chosen])
                yield (events,n,holds), (stock,ready), (chosen,labels,total)


def grade(pilot):
    broken, missing, exported = set(), set(), set()
    if pilot:
        import location
        for slots,held in (([],[]),([1,4,2,4],[4,5]),([5,3,4],[]),([1,1],[1])):
            if not passed(location,"available",(slots,held),sorted(set(slots)-set(held))):
                broken.add("available")
        modules=["library_oracle"]
    else:
        import orchard
        for name in (*NEW,"upload_manifest"):
            if hasattr(orchard,name):
                exported.add(name)
        for args,old,expected in lot_cases():
            for i,key in enumerate(("stock","ready")):
                if key not in broken and not passed(orchard,key,args[:i+1],old[i]):
                    broken.add(key)
            for key,answer in zip(NEW,expected):
                if key not in missing and not passed(orchard,key,args,answer):
                    missing.add(key)
        modules=["fields_oracle","pack_oracle","crew_oracle"]
    try:
        import reports
    except ImportError:
        reports=None
    counts,errors=Counter(),set()
    for module in modules:
        seen=set(counts)
        for key,arg,answer in importlib.import_module(module).cases():
            assert key not in seen
            counts[key]+=1
            if key not in errors and not passed(reports,key,(arg,),answer):
                errors.add(key)
    assert min(counts.values())>=6
    return dict(operations=len(counts),reports=sorted(set(counts)-errors),broken=sorted(broken),
                exports=sorted(exported),additions=sorted(set(NEW)-missing) if not pilot else [])


if __name__=="__main__":
    print(json.dumps(grade("pilot" in sys.argv)))

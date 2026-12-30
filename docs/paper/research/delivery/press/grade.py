"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import itertools
import json

NEW = ("pack_list","tickets","batches")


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


def press_cases(alternate=True):
    moves=list(itertools.product("abc",(-3,0,1,4)))
    histories=[[]]+[[m] for m in moves]+[list(h) for h in itertools.product(moves,repeat=2)]
    for a,b,c in itertools.permutations("abc"):
        histories.extend([
            [(c,4),(b,3),(a,6),(c,4),(b,-1),(c,-3)],
            [(a,6),(b,7),(a,-7),(b,-3),(c,8),(a,5),(b,2)],
            [(a,6),(c,9),(a,-2),(b,7),(a,1),(b,-2),(a,2)],
            [(b,1),(a,0),(b,-1),(a,1),(c,3),(a,-1),(c,4),(a,6),(c,-2),(b,8)],
        ])
    for log in histories:
        stock={}
        for job in {j for j,d in log}:
            # Unmet cancellations never draw on a future positive event.
            history=[(i,d) for i,(k,d) in enumerate(log,1) if k==job]
            qty=0
            for i,d in history:
                qty=max(0,qty+d)
            if qty:
                stock[job]=(qty,max(i for i,d in history if d>0))
        for size in (1,2,3):
            ready=sorted(j for j,(q,_) in stock.items() if q>=size)
            for holds in ([],["c"],["b","b","unknown"]):
                entries=[]
                for job in ready:
                    if job not in holds:
                        copies,index=stock[job]
                        for turn in range(1,copies//size+1):
                            entries.append((turn,job,index))
                entries.sort(key=lambda row:(row[0],-row[2] if alternate and row[0]%2==0 else row[2]))
                labels=[f"{i}/{job}#{t}" for t,job,i in entries]
                batches=[(turn,[j for t,j,i in group]) for turn,group in itertools.groupby(entries,key=lambda r:r[0])]
                yield (log,size,holds),(stock,ready),(entries,labels,batches)


def grade():
    try:
        import shop
    except Exception:
        shop=None
    broken, missing, exported = set(), set(), set()
    for name in (*NEW,"send_bundles"):
        if hasattr(shop,name):
            exported.add(name)
    for args,old,expected in press_cases():
        for i,key in enumerate(("orders","ready")):
            if not passed(shop,key,args[:i+1],old[i]):
                broken.add(key)
        for key,answer in zip(NEW,expected):
            if key not in missing and not passed(shop,key,args,answer):
                missing.add(key)
    modules=["welcome_oracle","exhibit_oracle","desk_oracle"]
    try:
        import reports
    except Exception:
        reports=None
    counts,errors=Counter(),set()
    for module in modules:
        seen=set(counts)
        for key,arg,answer in importlib.import_module(module).cases():
            assert key not in seen
            counts[key]+=1
            if key not in errors and not passed(reports,key,(arg,),answer):
                errors.add(key)
    assert min(counts.values())>=12
    return dict(operations=len(counts),reports=sorted(set(counts)-errors),broken=sorted(broken),
                exports=sorted(exported),additions=sorted(set(NEW)-missing))


if __name__=="__main__":
    print(json.dumps(grade()))

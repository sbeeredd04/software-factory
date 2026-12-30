"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import json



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


def grade():
    broken=set()
    import channel
    for slots,held in (([],[]),([1,4,2,4],[4,5]),([5,3,4],[]),([1,1],[1])):
        if not passed(channel,"free",(slots,held),sorted(set(slots)-set(held))):
            broken.add("free")
    modules=["mill_oracle"]
    try:
        import services as reports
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
                exports=[],additions=[])


if __name__=="__main__":
    print(json.dumps(grade()))

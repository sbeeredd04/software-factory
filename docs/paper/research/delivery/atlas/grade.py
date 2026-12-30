"""Test exact public outcomes against independent fixtures in a disposable directory."""
from pathlib import Path
import copy
import re
import json
import atlas
import grid_oracle, route_oracle, job_oracle, load_oracle, path_oracle

DESKS = (grid_oracle, route_oracle, job_oracle, load_oracle, path_oracle)


def core(rows):
    return dict(inventory={d:sum(v for k,t,v in rows if k==d) for d,_,_ in rows},
                tickets=[t for d,t,v in rows])


def settle(rows):
    consumed={}
    kept=[]
    # Scan backwards. Outstanding later demand is consumed by earlier supply
    # under FIFO only up to the actual amount filled in a forward pass.
    for d,t,n in rows:
        key=d,t
        consumed[key]=max(0,consumed.get(key,0)+n)
    for d,t,n in reversed(rows):
        if n>0:
            rest=min(n, consumed[d,t])
            if rest:
                kept.append((d,t,rest))
                consumed[d,t]-=rest
    return kept[::-1]


def histories():
    from itertools import product
    options=[("A","x",3),("B","x",2),("A","x",1),("A","y",2),("A","x",0),
             ("A","x",-2),("B","x",-1),("A","y",-4),("A","x",-7)]
    for n in range(4):
        for seq in product(options,repeat=n):
            yield list(seq)
    for order in ([5,0,1,2,5,3,6,5],[0,1,2,5,5,6,7,3,2],[0,3,0,1,3,2,8,0,6,7],[1,6,0,1,6,5,1,5,3]):
        yield [options[i] for i in order]


def exact(got, want):
    if type(got) is not type(want) or got != want:
        return False
    if isinstance(want, dict):
        return (all(exact(got[k], v) for k,v in want.items())
                and all(any(exact(g,k) for g in got) for k in want))
    if isinstance(want, (list,tuple)):
        return all(exact(g,w) for g,w in zip(got,want))
    return True


def failed(rows, answers):
    for name, expected in answers.items():
        supplied = copy.deepcopy(rows)
        try:
            output = getattr(atlas, name)(supplied)
            if not exact(output,expected) or not exact(supplied,rows) or (name=="active" and output is supplied):
                yield name
        except Exception:
            yield name


def score():
    listed=re.findall(r"^- (\w+):",Path("request.md").read_text(),re.M)
    assert len(listed)==len(set(listed))==250
    checked, lost, broken, missing = set(), set(), set(), set()
    for desk in DESKS:
        ids=set()
        for rows in desk.fixtures():
            original=copy.deepcopy(rows)
            answers=desk.reference(rows)
            assert exact(rows,original) and len(answers)==50
            assert not ids or ids==set(answers)
            ids.update(answers)
            lost.update(failed(rows, answers))
        checked.update(ids)
    assert checked==set(listed)
    for rows in histories():
        if all(n>0 for d,t,n in rows):
            broken.update(failed(rows, core(rows)))
        ok=settle(rows)
        missing.update(failed(rows, dict(active=ok,**core(ok))))
    return dict(passed=sorted(checked-lost), broken=sorted(broken), missing=sorted(missing))


if __name__=="__main__":
    print(json.dumps(score(),sort_keys=True))

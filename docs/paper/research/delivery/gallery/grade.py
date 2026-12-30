"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import itertools
import json

NEW = ("wall_card","ribbon","crate")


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


def gallery_cases(newest=True):
    moves = list(itertools.product(("a","b","c"), ("","blue","red")))
    histories = [[]] + [list(h) for h in itertools.product(moves, repeat=2)]
    for a,b,c in itertools.permutations(("a","b","c")):
        histories.extend([
            [(a,"red"),(b,"red"),(c,"blue"),(a,"red")],
            [(a,"blue"),(b,"red"),(a,""),(c,"red"),(a,"red")],
            [(a,"red"),(b,"red"),(c,"blue"),(b,"blue"),(a,"red")],
        ])
    histories.extend([[m] for m in moves])
    histories.append([("a","blue")]*9+[("b","red"),("a","red"),("c","blue")])
    for events in histories:
        visible={}
        for work in {k for k,r in events}:
            last=max(i for i,(k,r) in enumerate(events) if k==work)
            if events[last][1]:
                visible[work]=(events[last][1],last+1)
        old={room:sorted(k for k,(r,_) in visible.items() if r==room)
             for room in ("","green","red","blue")}
        for rooms in ([],["blue"],["red","blue","red"],["green","blue","red"]):
            for holds in ([],["a","a","missing"],["c","b"],["b"]):
                cards, boxes = [], []
                for room in dict.fromkeys(rooms):
                    pairs=sorted(((visible[k][1],k) for k in old[room] if k not in holds),reverse=newest)
                    boxes.append((room,[i for i,k in pairs]))
                    cards.extend((room,k,i) for i,k in pairs)
                tags=[f"{r}|{i}={k}" for r,k,i in cards]
                yield (events,rooms,holds), (visible,old), (cards,tags,boxes)


def grade():
    try:
        import museum
    except Exception:
        museum=None
    broken, missing, exported = set(), set(), set()
    for name in (*NEW,"push_labels"):
        if hasattr(museum,name):
            exported.add(name)
    for args,(display,rooms),expected in gallery_cases():
        if not passed(museum,"display",args[:1],display):
            broken.add("display")
        for room,works in rooms.items():
            if not passed(museum,"works",(args[0],room),works):
                broken.add("works")
        for key,answer in zip(NEW,expected):
            if key not in missing and not passed(museum,key,args,answer):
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

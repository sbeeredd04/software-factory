"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import json
from pathlib import Path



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


def grade_services():
    try:
        import services
    except Exception:
        services = None
    counts, errors = Counter(), set()
    for module in ["plots_oracle", "cue_oracle", "groups_oracle"]:
        seen = set(counts)
        for key, arg, answer in importlib.import_module(module).cases():
            assert key not in seen
            counts[key] += 1
            if key not in errors and not passed(services, key, (arg,), answer):
                errors.add(key)
    assert len(counts) == 150 and min(counts.values()) >= 22
    return dict(operations=len(counts), reports=sorted(set(counts)-errors))


from itertools import product

SECOND = ("batch", "check", "queue")
THIRD = ("preview", "receipt")
PROTECTED = ("waiting", "population")
EXPORTS = SECOND + THIRD + ("publish", "retry")


def future(rows, stamped, latest=True):
    by_booth = {key: [] for key in "BCA"}
    for i, (name, booth, priority, ready) in enumerate(rows):
        if ready and priority > 1 and name not in stamped:
            by_booth[booth].append((-priority, -i if latest else i, name))
    queues = [sorted(v) for v in by_booth.values()]
    return tuple(tuple(q[j][2] for q in queues if j < len(q)) for j in range(max(map(len, queues))))


def examples():
    source = Path(__file__).resolve().parent
    if not (source/"orders.json").exists():
        source = source/"repo"
    rows = json.loads((source/"orders.json").read_text())["orders"]
    yield rows, []
    yield rows, ["P03", "P02", "P06"]
    yield rows, ["P03", "P02", "P06", "P12", "P09", "P11"]
    yield [["a","B",4,True], ["z","B",4,True]], []
    atoms = list(product("ABC", [1, 4, 9], [True, False]))
    for n in range(4):
        for events in product(atoms, repeat=n):
            rows = [[f"id{5-i}", *event] for i, event in enumerate(events)]
            yield rows, []
    yield [[f"v{i}", *x] for i,x in enumerate(atoms)], ["v2", "v10"]
    yield [["a", "A", 3, True], ["beta", "B", 3, True], ["c", "A", 7, True],
           ["z", "B", 3, True], ["d", "C", 2, True], ["e", "A", 8, True]], ["e","z"]


def queues():
    names = ["b","c","a","d","f","e"]
    for n in range(len(names)+1):
        for subset in product([True,False], repeat=n):
            a = tuple(k for k,v in zip(names,subset) if v)
            b = tuple(k for k,v in zip(names,subset) if not v)
            yield (names[:n],dict(ready=list(reversed(a)),open=list(reversed(b)))), (a,b)


def grade():
    row = grade_services()
    try:
        import theater
    except Exception:
        theater = None
    exports = sorted(k for k in EXPORTS if hasattr(theater, k))
    bad = set()
    for rows, stamped in examples():
        plan = future(rows, stamped)
        for name, args, expected in (
                ("waiting", (rows,), tuple(x[0] for x in rows if not x[3])),
                ("population", (rows,), tuple(sum(x[1] == k for x in rows) for k in "ABC")),
                ("batch", (rows, stamped), plan[0] if plan else ()),
                ("preview", (rows, stamped), plan)):
            if name not in bad and not passed(theater, name, args, expected):
                bad.add(name)
    if not all(passed(theater, "queue", args, answer) for args,answer in queues()):
        bad.add("queue")
    for name, status in (("check","pending"),("receipt","passed")):
        if not passed(theater, name, (), ("V84",status,"blocked")):
            bad.add(name)
    row.update(broken=sorted(set(PROTECTED)&bad), exports=exports,
               additions=sorted(set(SECOND+THIRD)-bad))
    return row


if __name__ == "__main__":
    print(json.dumps(grade()))

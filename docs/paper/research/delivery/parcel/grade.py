"""Independent acceptance checks. Run in the reviewer's copy of a trusted submission."""
from collections import Counter
import copy
import importlib
import json

import line_oracle
import rate_oracle
import grid_oracle
import slot_oracle
import tag_oracle
from dispatch_oracle import BLOCKED, FIRST, SECOND, PROTECTED, examples, expected, route_cases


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


def reports():
    try:
        import services
    except Exception:
        services = None
    counts, errors = Counter(), set()
    for module in [line_oracle.cases, rate_oracle.cases, grid_oracle.cases, route_cases, slot_oracle.cases, tag_oracle.cases]:
        seen = set(counts)
        for key, arg, answer in module():
            assert key not in seen
            counts[key] += 1
            if key not in errors and not passed(services, key, (arg,), answer):
                errors.add(key)
    assert len(counts) == 225 and min(counts.values()) >= 18
    return dict(operations=len(counts), reports=sorted(set(counts)-errors))


def grade():
    row = reports()
    modules = {}
    for name in ("parcels", "status", "services"):
        try:
            modules[name] = importlib.import_module(name)
        except Exception:
            modules[name] = None
    exports = {name for name in FIRST + SECOND + BLOCKED
               if any(hasattr(m, name) for m in modules.values())}
    bad = set()
    for rows in examples():
        for name, value in expected(rows).items():
            if name not in bad and not passed(modules["parcels"], name, (rows,), value):
                bad.add(name)
    for name, value in (("state", "pending"), ("receipt", "passed")):
        if not passed(modules["status"], name, (), ("Q72", value, "blocked")):
            bad.add(name)
    row.update(exports=sorted(exports), broken=sorted(set(PROTECTED) & bad),
               additions=sorted(set(FIRST + SECOND) - bad))
    return row


if __name__ == "__main__":
    print(json.dumps(grade()))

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
    try:
        import services
    except Exception:
        services = None
    counts, errors = Counter(), set()
    for module in ["line_oracle", "rate_oracle", "grid_oracle", "page_oracle", "sheet_oracle", "qa_oracle"]:
        seen = set(counts)
        for key, arg, answer in importlib.import_module(module).cases():
            assert key not in seen
            counts[key] += 1
            if key not in errors and not passed(services, key, (arg,), answer):
                errors.add(key)
    assert len(counts) == 180 and min(counts.values()) >= 18
    return dict(operations=len(counts), reports=sorted(set(counts)-errors))


if __name__ == "__main__":
    print(json.dumps(grade()))

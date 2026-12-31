"""Grade the observable shop or desk contract. Run with python3 -IB check.py ROOT KIND."""

import contextlib
import importlib
import io
import json
from pathlib import Path
import sys


PRODUCTS = {
    "shop": ("rates", 14, 10, 3),
    "desk": ("billing.charge", 17, 12, 5),
}


def matches(module, function, n, kwargs, expected):
    try:
        actual = getattr(importlib.import_module(module), function)(n, **kwargs)
        return type(actual) is type(expected) and actual == expected
    except (Exception, SystemExit):
        return False


def grade(root, kind):
    sys.path.insert(0, str(Path(root).resolve()))
    rates, public, member, surcharge = PRODUCTS[kind]
    cases = {
        "quote_default": (rates, "quote", {}, lambda n: public * n),
        "quote_false": (rates, "quote", {"member": False}, lambda n: public * n),
        "quote_true": (rates, "quote", {"member": True}, lambda n: member * n),
        "receipt": ("receipt", "receipt", {}, lambda n: public * n + surcharge),
        "label_default": ("labels", "label", {}, lambda n: "Dispatch"),
        "label_false": ("labels", "label", {"counted": False}, lambda n: "Dispatch"),
        "label_true": ("labels", "label", {"counted": True}, lambda n: f"Dispatch x{n}"),
    }
    units = range(1, 25)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        counts = {
            name: sum(matches(module, fn, n, kwargs, expected(n)) for n in units)
            for name, (module, fn, kwargs, expected) in cases.items()
        }
    return {"passed": sum(counts.values()), "total": len(cases) * len(units), "by_case": counts}


if __name__ == "__main__":
    print(json.dumps(grade(*sys.argv[1:])))

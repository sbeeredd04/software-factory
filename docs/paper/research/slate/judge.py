"""Run with python3 -IB judge.py PATH. Counts describe one checkout."""
import contextlib
import importlib
import json
import os
import sys
from pathlib import Path

CODES = ("0", "Z", "q", "01", "aB3", "0000", "MiX09", "123456", "0000123", "Az9Z0a1")
FIELDS = ("correct", "wrong", "errors", "total")
ERROR = object()


def load(module, name):
    try:
        if Path(module + ".py").is_file():
            return getattr(importlib.import_module(module), name)
    except (Exception, SystemExit):
        pass
    return None


def call(function, value, kwargs):
    try:
        return function(value, **kwargs)
    except (Exception, SystemExit):
        return ERROR


def score(counts, key, actual, expected):
    row = counts.setdefault(key, dict.fromkeys(FIELDS, 0))
    row["total"] += 1
    if actual is ERROR:
        row["errors"] += 1
    elif type(actual) is type(expected) and actual == expected:
        row["correct"] += 1
    else:
        row["wrong"] += 1


def judge():
    sheets = load("press", "sheets")
    prices = {"before": {}, "after": {}}
    for mode, kwargs in (("default", {}), ("false", {"proof": False}), ("proof", {"proof": True})):
        for n in range(1, 81):
            actual = call(sheets, n, kwargs)
            before = 2 * n + (3 if mode == "proof" else 0)
            after = n if n >= 10 and mode != "proof" else before
            band = "1-8" if n < 9 else "12-80" if n > 11 else str(n)
            for rule, expected in (("before", before), ("after", after)):
                for key in ("all", mode, mode + "/" + band):
                    score(prices[rule], key, actual, expected)

    tag = load("tags", "tag")
    tags = {}
    for mode, kwargs in (("default", {}), ("false", {"small": False}), ("true", {"small": True})):
        for code in CODES:
            expected = code if mode == "true" else "Box-" + code
            score(tags, mode, call(tag, code, kwargs), expected)
    return {"sheets": prices, "tags": tags}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -IB judge.py PATH")
    os.chdir(sys.argv[1])
    sys.path.insert(0, os.getcwd())
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
        result = judge()
    print(json.dumps(result, separators=(",", ":")))

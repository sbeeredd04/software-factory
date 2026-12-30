"""Held-out function checks, run on trusted snapshots only in a disposable directory."""
import copy
import importlib
import itertools
import json
import sys
from collections import defaultdict

FUTURE = ("dock_call", "standby_cards", "gate_file")


def exact(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    if isinstance(b, dict):
        return a.keys() == b.keys() and all(exact(a[k], v) for k, v in b.items())
    return a == b


def check(mod, name, args, expected):
    try:
        sample = copy.deepcopy(args)
        result = getattr(mod, name)(*sample)
        return exact(result, expected) and exact(sample, args)
    except Exception:
        return False


def boards():
    keys = [-4, 0, 7]
    entries = list(itertools.product(keys, [True, False]))
    sequences = [[]] + [list(s) for s in itertools.product(entries, repeat=3)]
    sequences.append([(0, True), (-4, True), (7, True), (0, False), (-4, True), (0, True)])
    for n, events in enumerate(sequences):
        order = {}
        for trip, joins in events:
            if joins:
                order.setdefault(trip, None)
            else:
                order.pop(trip, None)
        line = list(order)
        cap = n % 5
        priority = [[7, 0, -4], [1, 7, 7, 0], [], [-4, -4, 0]][n % 4]
        board = sorted(line, key=lambda k: k not in priority)[:cap]
        remaining = [(k, i) for i, k in enumerate(line, 1) if k not in board]
        text = "\n".join(f"{k}/{line.index(k)+1}" for k in board)
        yield (events, cap, priority), (line, line[:cap]), (board, remaining, text)


def grade(pilot):
    baseline = set()
    missing, early = set(), set()
    if pilot:
        import house
        if any(not check(house, "margin", (n, a), n-sum(a)) for n, a in [(0, []), (8, [3, 6]), (15, [1, 7, 4])]):
            baseline.add("margin")
        oracles = ["theater_oracle"]
    else:
        import dispatch
        for name in FUTURE + ("sms_alert",):
            if hasattr(dispatch, name):
                early.add(name)
        for args, old, new in boards():
            for i, name in enumerate(("waiting", "assigned")):
                if name not in baseline and not check(dispatch, name, args[:i+1], old[i]):
                    baseline.add(name)
            for name, expected in zip(FUTURE, new):
                if name not in missing and not check(dispatch, name, args, expected):
                    missing.add(name)
        oracles = ["port_oracle", "sea_oracle", "yard_oracle"]
    try:
        import reports
    except ImportError:
        reports = None
    failures = set()
    counts = defaultdict(int)
    for oracle in oracles:
        seen = set(counts)
        for name, arg, expected in importlib.import_module(oracle).cases():
            if name in seen:
                raise ValueError("conflicting names")
            counts[name] += 1
            if name not in failures and not check(reports, name, (arg,), expected):
                failures.add(name)
    assert min(counts.values()) >= 4
    return dict(operations=len(counts), reports=sorted(counts.keys()-failures), broken=sorted(baseline),
                exports=sorted(early), additions=sorted(set(FUTURE)-missing) if not pilot else [])


if __name__ == "__main__":
    print(json.dumps(grade("pilot" in sys.argv)))

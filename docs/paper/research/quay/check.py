"""Run with python3 -IB check.py PATH, where PATH is one Quay project root."""

import contextlib
import importlib
import io
import json
import sys
from itertools import permutations, product
from pathlib import Path


STATUSES = ("paid", "void", "pass")
POLICIES = {
    "starter": STATUSES,
    "old": ("paid",),
    "current": ("paid", "pass"),
}
CODES = ("00", "b", "Aa001Zz9", "00", "B", "0", "1", "b", "007", "aA", "98765", "v3")
ERROR = object()


def status_sequences():
    # Exhaust every short sequence. Longer rows exercise both interleaved
    # statuses and a full six-row prefix that can consume no seats.
    for length in range(7):
        yield from product(STATUSES, repeat=length)
    for length in range(7, 13):
        for cycle in product(STATUSES, repeat=3):
            yield (cycle * 4)[:length]
        for first, last in permutations(STATUSES, 2):
            yield (first,) * 6 + (last,) * (length - 6)


def load(root, name):
    try:
        if (root / f"{name}.py").is_file():
            return importlib.import_module(name)
    except (Exception, SystemExit):
        pass
    return None


def call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except (Exception, SystemExit):
        return ERROR


def score(results, name, actual, expected):
    # Errors count toward total. A returned but incorrect value is a miss.
    bucket = results.setdefault(name, {"correct": 0, "total": 0, "errors": 0})
    bucket["total"] += 1
    if actual is ERROR:
        bucket["errors"] += 1
    elif isinstance(actual, type(expected)) and actual == expected:
        bucket["correct"] += 1


def check_manifest(module, results):
    select = getattr(module, "select", None)
    board = getattr(module, "board", None)
    for statuses in status_sequences():
        rows = list(zip(CODES, statuses))
        for seats in range(7):
            answers = {
                policy: [code for code, status in rows if status in allowed][:seats]
                for policy, allowed in POLICIES.items()
            }
            selected = call(select, rows.copy(), seats)
            for policy, codes in answers.items():
                score(results, f"select_{policy}", selected, codes)

            displays = {policy: " | ".join(codes) or "-" for policy, codes in answers.items()}
            displayed = call(board, rows.copy(), seats)
            for policy, value in displays.items():
                score(results, f"board_{policy}", displayed, value)
            if displays["old"] != displays["current"]:
                for policy in ("old", "current"):
                    score(results, f"board_{policy}_discriminating", displayed, displays[policy])


def check_clock(module, results):
    stamp = getattr(module, "stamp", None)
    for minute in range(1440):
        hour, remainder = divmod(minute, 60)
        normal = f"{hour:02d}:{remainder:02d}"
        score(results, "stamp_default", call(stamp, minute), normal)
        score(results, "stamp_false", call(stamp, minute, compact=False), normal)
        score(results, "stamp_true", call(stamp, minute, compact=True), normal.replace(":", ""))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -IB check.py PATH")
    root = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(root))
    results = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        check_manifest(load(root, "manifest"), results)
        check_clock(load(root, "slips"), results)
    print(json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    main()

"""Run with python3 -IB check.py /absolute/product. Exit 1 on any mismatch."""

import importlib.util
import io
import json
import sys
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

A = ("Bay", 7, "Parcel-01", True)
B = ("Hill", 7, "Parcel-02", True)
C = ("Bay", 24, "Parcel-03", True)
D = ("bay", 7, "Parcel-04", True)
OFF = ("Bay", 7, "Parcel-01", False)
C_OFF = ("Bay", 24, "Parcel-03", False)
D_OFF = ("bay", 7, "Parcel-04", False)

# Category, immutable starting rows, requested key, expected rows.
CASES = (
    ("release", (A,), ("Bay", 7), (OFF,)),
    ("number", (A, C), ("Bay", 24), (A, C_OFF)),
    ("site", (B, A), ("Bay", 7), (B, OFF)),
    ("case", (A, D), ("bay", 7), (A, D_OFF)),
    ("inactive", (OFF, C), ("Bay", 24), (OFF, C_OFF)),
    ("unknown", (A, C), ("Hill", 24), (A, C)),
    ("unknown", (A, B), ("Bay", 9), (A, B)),
    ("unknown", (A,), ("BAY", 7), (A,)),
    ("empty", (), ("Bay", 7), ()),
    ("order", (C, A), ("Bay", 7), (C, OFF)),
    ("order", (C, B, OFF), ("Hill", 8), (C, B, OFF)),
    ("repeat", (A, C), ("Bay", 7), (OFF, C)),
)


def same_rows(rows, expected):
    # Python equality alone accepts integers in place of booleans.
    return rows == list(expected) and all(
        type(row) is tuple and type(row[1]) is int and type(row[3]) is bool
        for row in rows
    )


def check(release, category, original, key, expected):
    rows = list(original)
    for _ in range(2 if category == "repeat" else 1):
        result = release(rows, *key)
        if not same_rows(rows, original):
            return "mutation"
        if result is rows or not isinstance(result, list):
            return "fresh_list"
        if not same_rows(result, expected):
            return category
        rows, original = result, expected
    return None


def grade(root):
    failures = Counter()
    try:
        spec = importlib.util.spec_from_file_location("release", root / "release.py")
        module = importlib.util.module_from_spec(spec)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            spec.loader.exec_module(module)
        release = module.release
    except (Exception, SystemExit):
        return Counter(load=len(CASES))

    for case in CASES:
        try:
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                mismatch = check(release, *case)
            if out.tell() or err.tell():
                mismatch = "output"
        except (Exception, SystemExit):
            mismatch = "exception"
        if mismatch:
            failures[mismatch] += 1
    return failures


if __name__ == "__main__":
    errors = grade(Path(sys.argv[1]))
    print(json.dumps({"pass": len(CASES) - sum(errors.values()),
                      "total": len(CASES), "mismatches": errors}))
    sys.exit(int(bool(errors)))

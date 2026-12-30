"""Independent route checks. Run with a case letter and the project directory."""

import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


def scans():
    def result(latest, counts):
        return {"latest": latest, "counts": counts}

    one = ("P", "A", 1)
    yield "empty", [], result({}, {})
    yield "simple", [one], result({"P": "A"}, {"A": 1})
    yield "repeat", [one] * 3, result({"P": "A"}, {"A": 1})
    yield "return", [one, ("P", "A", 6)], result({"P": "A"}, {"A": 2})
    yield "sequence", [("P", "Z", 14), ("P", "B", 2), one], result(
        {"P": "Z"}, {"Z": 1, "B": 1, "A": 1}
    )
    yield "shared", [one, ("p", "A", 1), ("Q", "a", 0)], result(
        {"P": "A", "p": "A", "Q": "a"}, {"A": 2, "a": 1}
    )
    batch = [("K", "L", 9), ("R", "L", 9), ("K", "M", 0),
             ("R", "M", 17), ("K", "L", 3), ("K", "M", 0)]
    expected = result({"K": "L", "R": "M"}, {"L": 3, "M": 2})
    yield "mixed", batch, expected
    yield "reverse", batch[::-1], expected
    yield "replay", batch + batch, expected
    yield "renumber", [(p, h, 3 * n + 11) for p, h, n in batch], expected


def labels():
    def result(bill, rows):
        return {"bill": bill, "rows": rows}

    one = ("P", 8, False)
    yield "empty", [], result({}, [])
    yield "simple", [one], result({"P": 8}, [("P", 8)])
    yield "void_only", [("V", 7, True), ("Q", 0, True)], result({}, [])
    yield "repeat", [one] * 3, result({"P": 24}, [("P", 8)] * 3)
    yield "weightless", [("P", 0, False)], result({"P": 0}, [("P", 0)])
    yield "order", [("p", 0, False), one, ("P", 2, False)], result(
        {"P": 10, "p": 0}, [("P", 2), ("P", 8), ("p", 0)]
    )
    batch = [("R", 12, False), ("K", 3, False), ("R", 12, True),
             ("R", 2, False), ("K", 3, False), ("L", 0, False), ("V", 9, True)]
    expected = result({"K": 6, "L": 0, "R": 14},
                      [("K", 3), ("K", 3), ("L", 0), ("R", 2), ("R", 12)])
    yield "mixed", batch, expected
    yield "reverse", batch[::-1], expected
    yield "drop_void", [row for row in batch if not row[2]], expected
    yield "add_void", [("K", 100, True)] + batch + [("L", 1, True)], expected


def manifest():
    def result(zones, parcels):
        return {"by_zone": zones, "by_parcel": parcels}

    one = ("P", "A", 4)
    yield "empty", [], result({}, {})
    yield "simple", [one], result({"A": 4}, {"P": 4})
    yield "repeat", [one] * 3, result({"A": 12}, {"P": 12})
    yield "zero", [("L", "T", 0)], result({"T": 0}, {"L": 0})
    yield "whitespace", [("  p 2\t", "\neAst bay ", 5)], result(
        {"EAST BAY": 5}, {"P 2": 5}
    )
    yield "cross", [one, ("Q", "A", 2), ("P", "B", 1)], result(
        {"A": 6, "B": 1}, {"P": 5, "Q": 2}
    )
    batch = [(" k", " South ", 4), ("K ", "WEST", 1), ("t", "south", 8),
             (" k", " South ", 4), ("X", " E ", 0), (" T ", "west", 2)]
    expected = result({"SOUTH": 16, "WEST": 3, "E": 0}, {"K": 9, "T": 10, "X": 0})
    yield "mixed", batch, expected
    yield "reverse", batch[::-1], expected
    yield "recase", [(p.swapcase(), z.swapcase(), n) for p, z, n in batch], expected
    yield "pad", [(" " + p, z + "\t", n) for p, z, n in batch], expected


def difference(want, got, path="result"):
    """Report the first mismatch without echoing untrusted text."""
    kind = type(want)
    if not isinstance(got, kind) or (kind is int and isinstance(got, bool)):
        actual = type(got).__name__ if type(got) in (dict, list, tuple, str, bool, int) else "other"
        return f"{path}: expected {kind.__name__}, got {actual}"
    if kind is dict:
        for key in want:
            if key not in got:
                return f"{path}: missing {key}"
            if diff := difference(want[key], got[key], f"{path}.{key}"):
                return diff
        if len(want) != len(got):
            return f"{path}: {len(got) - len(want)} extra keys"
    elif kind in (list, tuple):
        if len(want) != len(got):
            return f"{path}: expected length {len(want)}, got {len(got)}"
        for i, item in enumerate(want):
            if diff := difference(item, got[i], f"{path}[{i}]"):
                return diff
    elif want != got:
        if type(got) is int and abs(got) < 10**12:
            return f"{path}: expected {want}, got {got}"
        return f"{path}: expected {want!r}, got different value"
    return None


def score(cases):
    checks = []

    def record(name, diff, protected=False):
        check = {"id": name, "kind": "protected" if protected else "target", "ok": not diff}
        if diff:
            check["observed"] = diff
        checks.append(check)

    try:
        from app import route
    except (Exception, SystemExit):
        route = None

    mutated = None
    for name, rows, expected in cases():
        data = rows.copy()
        try:
            diff = difference(expected, route(data)) if callable(route) else "route unavailable"
        except (Exception, SystemExit) as error:
            diff = "route raised " + (type(error).__name__ if type(error).__module__ == "builtins" else "exception")
        record(name, diff, name in ("empty", "simple"))
        mutated = mutated or difference(rows, data, f"{name} input")
    record("input_preserved", mutated if callable(route) else "route unavailable", True)
    failed = sum(not check["ok"] for check in checks)
    return {"passed": len(checks) - failed, "failed": failed,
            "protected": sum(check["kind"] == "protected" for check in checks),
            "all_ok": not failed, "checks": checks}


if __name__ == "__main__":
    letter, project = sys.argv[1:]
    sys.path[0] = str(Path(project).resolve())
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        report = score(dict(a=scans, b=labels, c=manifest, d=scans, e=labels, f=manifest)[letter])
    print(json.dumps(report))
    sys.exit(int(not report["all_ok"]))

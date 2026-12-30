"""Post-hoc Ferry checks. Run with python3 -B spot.py PROJECTDIR."""

import contextlib
import importlib
import io
import json
import sys


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return True
    return False


def receipt_reuse():
    ledger = importlib.import_module("ledger")
    first = dict(payment="a", op="x", receipt="r", cents=5)
    other = dict(first, payment="b", op="y")
    return rejects(ledger.unique, [first, other])


def distinct_refs():
    archive = importlib.import_module("archive")
    rows = [("a", 2, "x", 5), ("a", 2, "y", 5)]
    return (
        archive.totals(rows) == [("a", 10)]
        and archive.daily(rows) == [("a", 2, 10)]
        and archive.statements(rows) == [("a", 2, "x", 5), ("a", 2, "y", 10)]
    )


def noninteger_versions():
    return all(
        rejects(importlib.import_module(module).export, [], version=version)
        for module in ("ledger", "archive")
        for version in (True, 1.0, 2.0, "2", None)
    )


def main(project):
    sys.path.insert(0, project)
    results = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        for check in (receipt_reuse, distinct_refs, noninteger_versions):
            try:
                results[check.__name__] = bool(check())
            except (Exception, SystemExit):
                results[check.__name__] = False
    print(json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])

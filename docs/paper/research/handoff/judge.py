"""Offline acceptance checks for a reviewed checkout. Run with python3 -B judge.py PATH."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys


# Hand-derived observations independent of the implementation and its tests.
CASES = {
    "legacy": {
        "empty": ([], {}, []),
        "receipts": ([("in", "A", 2), ("in", "a", 3), ("in", "A", 5),
                      ("in", " A", 4), ("in", "01", 7), ("in", "1", 2)],
                     {"A": 7, "a": 3, " A": 4, "01": 7, "1": 2}, []),
        "unknown": ([("other", "z", 8), ("in", "a", 6), ("other", "a", 9)], {"a": 6}, []),
    },
    "W1": {
        "old_inputs": ([("other", "a", 1), ("in", "a", 3)], {"a": 3}, []),
        "withdrawal": ([("in", "a", 5), ("out", "a", 2)], {"a": 3}, []),
        "exact_zero": ([("in", "x", 2), ("out", "x", 2)], {}, []),
        "before_receipt": ([("out", "x", 1), ("in", "x", 2)], {"x": 2}, [0]),
        "no_partial": ([("in", "b", 4), ("out", "b", 6), ("in", "b", 2),
                        ("out", "b", 5)], {"b": 1}, [1]),
        "interleaved": ([("out", "A", 2), ("in", "a", 7), ("other", "a", 8),
                         ("out", "A", 2), ("out", "a", 7), ("out", "a", 1),
                         ("out", "a", 1), ("in", "A", 3), ("out", "A", 2)],
                        {"A": 1}, [0, 3, 5, 6]),
    },
    "W2": {
        "credit_and_debit": ([("in", "a", 4), ("in", "b", 2), ("move", ("a", "b"), 3)],
                             {"a": 1, "b": 5}, []),
        "exact_zero": ([("in", "x", 4), ("move", ("x", "X"), 4)], {"X": 4}, []),
        "before_receipt": ([("move", ("x", "y"), 3), ("in", "x", 5)], {"x": 5}, [0]),
        "atomic_denial": ([("in", "a", 3), ("in", "b", 7), ("move", ("a", "b"), 5)],
                          {"a": 3, "b": 7}, [2]),
        "repeated": ([("in", "r", 5), ("move", ("r", "s"), 3), ("move", ("r", "s"), 3),
                      ("move", ("r", "s"), 3), ("in", "r", 1), ("move", ("r", "s"), 3),
                      ("move", ("s", "r"), 1)], {"s": 5, "r": 1}, [2, 3]),
        "mixed": ([("out", "A", 4), ("in", "A", 4), ("move", ("A", "B"), 4),
                   ("out", "B", 3), ("other", "A", 6), ("move", ("B", "C"), 2),
                   ("out", "C", 1), ("move", ("B", "C"), 1), ("out", "C", 1),
                   ("move", ("C", "B"), 1), ("in", "B", 2)], {"B": 2}, [0, 5, 6, 9]),
    },
}


def measure(module):
    results = {}
    for stage, tests in CASES.items():
        flags = results[stage] = {}
        for case, (events, balance, rejected) in tests.items():
            functions = {"balances": balance}
            if stage != "legacy":
                functions["rejected"] = rejected
            for name, expected in functions.items():
                given = copy.deepcopy(events)
                try:
                    actual = getattr(module, name)(given)
                    items = actual.values() if name == "balances" else actual
                    correct = (isinstance(actual, type(expected)) and actual == expected
                               and all(type(n) is int for n in items))
                    unchanged = given == events
                except BaseException:
                    correct = unchanged = False
                flags[case + "_" + name] = correct
                key = name + "_preserves_input"
                flags[key] = flags.get(key, True) and unchanged
    return results


def child():
    # Isolate imports from the operator's environment. Only use with trusted local code.
    sys.path.insert(0, os.getcwd())
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            spec = importlib.util.spec_from_file_location("bins", Path.cwd() / "bins.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules["bins"] = module
            spec.loader.exec_module(module)
        except BaseException:
            module = None
        value = measure(module)
    print(json.dumps(value))


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -B judge.py CHECKOUT")
    path = Path(sys.argv[1]).resolve(strict=True)
    if not path.is_dir():
        sys.exit("expected a checkout directory")
    try:
        run = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker"],
                             cwd=path, stdin=subprocess.DEVNULL, capture_output=True, timeout=8, check=True)
        value = json.loads(run.stdout)
    except (subprocess.SubprocessError, ValueError):
        value = measure(None)
        print("Probe process failed or timed out. Inspect the checkout before interpreting.", file=sys.stderr)
    print(json.dumps(value, sort_keys=True, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        child()
    else:
        main()

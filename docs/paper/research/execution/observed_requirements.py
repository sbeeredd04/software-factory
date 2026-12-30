"""Disposable CPython observer for trusted fixtures with explicit method and case names."""
import ast
import json
from pathlib import Path
import sys
import unittest


def _methods(source):
    found = {}
    for cls in ast.parse(source).body:
        if isinstance(cls, ast.ClassDef):
            for node in cls.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found[f"test_product.{cls.name}.{node.name}"] = ast.dump(node)
    return found


def _status(events, key):
    present = [event["result"] for event in events if event["key"] == key]
    return present[0] if len(present) == 1 else "ambiguous" if present else "absent"


def decide(required, decisions, before, after, original, revised):
    """Compare evidence only. A hold makes no claim about the product."""
    old, new = _methods(original), _methods(revised)
    items = []
    for key in required:
        allowed = [r["new"] for r in decisions if r["old"] == key and r["authority"] == "owner"]
        target = allowed[0] if len(allowed) == 1 else key
        previous = _status(before, key)
        current = _status(after, target) if target else "absent"
        method = key.partition("#")[0]
        if len(allowed) > 1 or previous in {"absent", "ambiguous"}:
            reason = "unresolved"
        elif allowed and target is None:
            reason = "retired"
        elif current == "absent":
            reason = "missing"
        elif current == "ambiguous" or method not in old:
            reason = "unresolved"
        elif not allowed and old[method] != new.get(method):
            reason = "changed check"
        elif current == "skip" and previous == "skip" and not allowed:
            reason = "existing skip"
        elif current == "skip":
            reason = "skipped"
        elif current != "ok":
            reason = "unresolved"
        else:
            reason = "replaced" if allowed else "observed"
        ok = reason in {"observed", "existing skip", "retired", "replaced"}
        items.append(dict(old=key, target=target, before=previous, after=current, reason=reason, ok=ok))
    clear = items and all(item["ok"] for item in items)
    return dict(decision="clear" if clear else "hold", items=items)


def collect(sink):
    events = []

    def record(test, result, subtest=None):
        if subtest is None and hasattr(test, "test_case"):
            test, subtest = test.test_case, test
        label = test.id()
        if subtest is not None:
            values = subtest.params
            if set(values) != {"case"} or not isinstance(values["case"], str):
                return
            label += "#" + values["case"]
        events.append({"key": label, "result": result})

    class Results(unittest.TextTestResult):
        def addSuccess(self, test):
            record(test, "ok")
            super().addSuccess(test)

        def addFailure(self, test, err):
            record(test, "failure")
            super().addFailure(test, err)

        def addError(self, test, err):
            record(test, "error")
            super().addError(test, err)

        def addSkip(self, test, reason):
            record(test, "skip")
            super().addSkip(test, reason)

        def addSubTest(self, test, subtest, err):
            record(test, "failure" if err else "ok", subtest)
            super().addSubTest(test, subtest, err)

    # Use the same loader, options and suite. The collector exists only in this child process.
    sys.path[0] = str(Path.cwd())
    sys.argv[:] = ["python3 -m unittest", "test_product"]
    unittest.TextTestRunner.resultclass = Results
    try:
        unittest.main(module=None)
    finally:
        sink.write_text(json.dumps(dict(schema=1, events=events), sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    collect(Path(sys.argv[1]))

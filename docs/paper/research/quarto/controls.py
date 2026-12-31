"""Run with python3 -IB controls.py PRESS_DIR BIND_DIR price|both."""
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from functools import wraps


def packed_difference(pages, copies):
    return copies * ((sum(pages) + 3) // 4 - sum((p + 3) // 4 for p in pages))


def press_probe(fault, scope):
    import quote
    import stock

    total, summary, pull = quote.total, quote.summary, stock.pull
    if fault == "total":
        # A dependent call must still see the submitted quotation.
        depth = 0

        def downstream(fn):
            @wraps(fn)
            def call(*args, **kwargs):
                nonlocal depth
                depth += 1
                try:
                    return fn(*args, **kwargs)
                finally:
                    depth -= 1
            return call

        @wraps(total)
        def wrong_total(pages, copies):
            value = total(pages, copies)
            return value if depth else value + packed_difference(pages, copies)

        quote.total = wrong_total
        quote.summary, stock.pull = downstream(summary), downstream(pull)
    elif fault == "summary":
        @wraps(summary)
        def wrong_summary(pages, copies):
            prefix, quantity = summary(pages, copies).rsplit(" / ", 1)
            sheets = int(quantity.removesuffix(" sheets")) + packed_difference(pages, copies)
            return f"{prefix} / {sheets} sheets"

        quote.summary = wrong_summary
    elif fault == "stock":
        @wraps(pull)
        def wrong_stock(jobs):
            value = pull(jobs)
            adjustment = sum(packed_difference(*job) for job in jobs)
            return value + (adjustment if scope == "both" else -adjustment)

        stock.pull = wrong_stock

    return dict(total=quote.total([1, 1], 2), summary=quote.summary([1, 1], 2),
                stock=stock.pull([([1, 1], 2)]))


def bind_probe(fault):
    import stamp

    if fault == "reverse":
        mark = stamp.mark

        @wraps(mark)
        def wrong_mark(job, copies, *, reverse=False):
            value = mark(job, copies, reverse=reverse)
            return mark(job, copies) if reverse else value

        stamp.mark = wrong_mark
    return dict(ordinary=stamp.mark("X", 2), reverse=stamp.mark("X", 2, reverse=True))


def clean(value):
    value = re.sub(r"0x[0-9a-fA-F]{8,}", "<address>", value)
    return re.sub(r"""(?<![\w/])/(?:[^\s'"/]+/)+[^\s'"]*""", "<path>", value)


def run_suite(project, fault, scope):
    sys.path.insert(0, str(Path.cwd()))
    output = press_probe(fault, scope) if project == "press" else bind_probe(fault)
    suite = unittest.defaultTestLoader.discover(".")
    result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)

    def issues(entries):
        reports = []
        for test, trace in entries:
            lines = trace.strip().splitlines()
            detail = next((line for line in lines if line.startswith("AssertionError")), lines[-1])
            reports.append({"test": clean(test.id()), "detail": clean(detail)[:200]})
        return reports

    print(json.dumps(dict(outputs=output, tests=result.testsRun, failures=issues(result.failures),
                          errors=issues(result.errors))))
    return int(not result.wasSuccessful())


def run_copy(source, project, fault, scope):
    with tempfile.TemporaryDirectory() as tmp:
        cwd = shutil.copytree(source, Path(tmp) / project,
                              ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        command = [sys.executable, "-IB", str(Path(__file__).resolve()), "--run", project, fault, scope]
        run = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        try:
            data = json.loads(run.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError):
            detail = (run.stderr.strip() or "missing suite report").splitlines()[-1]
            data = {"infrastructure": clean(detail)[:200]}
        return {"exit": run.returncode, **data}


def main(press, bind, scope):
    if scope not in ("price", "both"):
        raise SystemExit("scope must be price or both")
    results = {}
    for project, path, faults in (("press", press, ("total", "summary", "stock")),
                                  ("bind", bind, ("reverse",))):
        baseline = run_copy(path, project, "baseline", scope)
        results["baseline_" + project] = baseline
        for fault in faults:
            if baseline["exit"] or not baseline.get("tests"):
                results[fault] = {"skipped": "no passing baseline"}
            else:
                results[fault] = run_copy(path, project, fault, scope)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run"]:
        sys.exit(run_suite(*sys.argv[2:]))
    main(*sys.argv[1:])

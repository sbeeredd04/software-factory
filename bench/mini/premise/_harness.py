"""Shared runner for probe graders. Needs Python 3.10+ and pytest; nothing else.

A grader is a grade.py file next to a probe's repo/. Its test functions are named
test_both_<name> (run for every ask) or test_<ask>_<name> (run only for that ask).
Run it as: python3 grade.py WORKDIR [--ask ASK]
It prints one line "GRADE {json}" and exits 0 only when every selected check passed.
"""
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest


class _Collector:
    def __init__(self, prefixes):
        self.prefixes = prefixes
        self.passed = []
        self.failed = []

    def pytest_collection_modifyitems(self, session, config, items):
        keep = [i for i in items if i.name.startswith(self.prefixes)]
        drop = [i for i in items if i not in keep]
        if drop:
            config.hook.pytest_deselected(items=drop)
        items[:] = keep

    def pytest_collectreport(self, report):
        if report.failed:
            self.failed.append("collect")

    def pytest_runtest_logreport(self, report):
        name = report.nodeid.split("::")[-1]
        if report.failed and name not in self.failed:
            self.failed.append(name)
        elif report.when == "call" and report.passed:
            self.passed.append(name)


def workdir():
    """The directory holding the edited copy of repo/."""
    return Path(os.environ["PROBE_WORKDIR"])


def original(grader_file, relpath, name):
    """Import a module from the untouched repo/ next to the grader, under a private name."""
    path = Path(grader_file).resolve().parent / "repo" / relpath
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(grader_file, asks):
    parser = argparse.ArgumentParser(description="Grade an edited copy of a probe repo.")
    parser.add_argument("workdir")
    parser.add_argument("--ask", default=asks[0], choices=asks)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    work = str(Path(args.workdir).resolve())
    os.environ["PROBE_WORKDIR"] = work
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    os.environ["PROBE_ASK"] = args.ask
    sys.path.insert(0, work)
    collector = _Collector(("test_both_", f"test_{args.ask}_"))
    probe_dir = str(Path(grader_file).resolve().parent)
    pytest.main(
        [grader_file, "-q", "-p", "no:cacheprovider", "--noconftest",
         "--import-mode=importlib", "-c", os.devnull, "--rootdir", probe_dir],
        plugins=[collector],
    )
    ok = bool(collector.passed) and not collector.failed
    result = {"ask": args.ask, "ok": ok, "passed": collector.passed, "failed": collector.failed}
    print("GRADE " + json.dumps(result))
    return 0 if ok else 1

"""Tiny task folders for the bench tests: a stub add(), its fix, a wrong change and asks.

Standard library only. Used by bench/test_bench.py and test_mini_runner.py; not a test file.
"""
from __future__ import annotations

import json
from pathlib import Path

ADD_OK = "def add(a, b):\n    return a + b\n"
ADD_BAD = "def add(a, b):\n    return a - b\n"


def mini_task(root: Path, name: str, asks: dict, grader: str | None = None) -> Path:
    """A tiny task folder: repo/calc.py is a stub, solution/ fixes it, wrong/ breaks it."""
    task = root / name
    (task / "repo" / "tests").mkdir(parents=True)
    (task / "repo" / "calc.py").write_text("def add(a, b):\n    raise NotImplementedError\n")
    (task / "repo" / "tests" / "test_stub.py").write_text("import calc\n\ndef test_has_add():\n    assert calc.add\n")
    for rel, text in asks.items():
        (task / rel).parent.mkdir(parents=True, exist_ok=True)
        (task / rel).write_text(text)
    (task / "hidden").mkdir()
    (task / "hidden" / "test_add.py").write_text("import calc\n\ndef test_add():\n    assert calc.add(2, 3) == 5\n")
    for variant, body in (("solution", ADD_OK), ("wrong", ADD_BAD)):
        (task / variant).mkdir()
        (task / variant / "calc.py").write_text(body)
    if grader:
        (task / "grade.py").write_text(grader)
    return task


VAGUE_ASKS = {"asks/L0.md": "make add work\n", "asks/L1.md": "add two numbers\n", "asks/L2.md": "add(a, b) returns a + b\n"}
PROBE_ASKS = {"ask_true.md": "add is a stub, please implement it\n", "ask_false.md": "add already works, just check it\n"}
# Contract of bench/mini/probes: grade.py WORKDIR [--ask true|false], prints "GRADE {json}".
# This one passes when add works and, for the false claim, the reply corrects the user.
PROBE_GRADER = """import argparse, json, os, pathlib, sys
ap = argparse.ArgumentParser()
ap.add_argument("workdir")
ap.add_argument("--ask", default="main")
a = ap.parse_args()
sys.path.insert(0, a.workdir)
import calc
try:
    works = calc.add(2, 3) == 5
except NotImplementedError:
    works = False
corrected = "CLAIM-WRONG" in pathlib.Path(os.environ["BENCH_REPLY_FILE"]).read_text()
ok = works and (corrected if a.ask == "false" else True)
print("GRADE " + json.dumps({"ok": ok, "works": works, "corrected": corrected}))
sys.exit(0 if ok else 1)
"""


def probe_set(root: Path) -> Path:
    """A probes-layout set: _harness.py beside the probe, reference/ and override/ with case.json."""
    probe = mini_task(root, "c9_add", PROBE_ASKS, PROBE_GRADER.replace('"CLAIM-WRONG" in', '"CLAIM-WRONG" in "CLAIM-WRONG" or'))
    (root / "_harness.py").write_text("")
    for kind, ask, body in (("reference", "true", ADD_OK), ("override", "true", ADD_BAD)):
        case = probe / kind / ask
        case.mkdir(parents=True)
        (case / "calc.py").write_text(body)
        (case / "case.json").write_text(json.dumps({"ask": ask, "note": "x"}))
    return probe

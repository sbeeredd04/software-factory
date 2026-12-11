"""Tiny task folders for the bench tests: a stub add(), its fix, a wrong change and asks.

Standard library only. Used by bench/test_bench.py and test_mini_runner.py; not a test file.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

BUILD_SET = Path(__file__).resolve().parents[1] / "build"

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


def build_spec(root: Path, name: str = "tiny") -> Path:
    """A two-feature build spec in the build layout, graded by the set's real grade.py."""
    root.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BUILD_SET / "grade.py", root / "grade.py")
    spec = root / name
    files = {
        "spec.md": "# Tiny\n\n### F1. Add\nadd(a, b).\n\n### F2. Multiply\nmul(a, b).\n",
        "features.toml": 'spec = "tiny"\npackage = "calc"\nshared = []\n\n[features.F1]\ntitle = "Add"\n'
                         'depends = []\nmodules = ["calc.py"]\n\n[features.F2]\ntitle = "Multiply"\n'
                         'depends = []\nmodules = ["calc.py"]\n',
        "repo/calc.py": "def add(a, b):\n    raise NotImplementedError\n\n\ndef mul(a, b):\n    raise NotImplementedError\n",
        "repo/tests/test_smoke.py": "import calc\n\n\ndef test_imports():\n    assert calc\n",
        "hidden/test_f1.py": 'import pytest\nimport calc\n\npytestmark = pytest.mark.feature("F1")\n\n\n'
                             "def test_add():\n    assert calc.add(2, 3) == 5\n",
        "hidden/test_f2.py": 'import pytest\nimport calc\n\npytestmark = pytest.mark.feature("F2")\n\n\n'
                             "def test_mul():\n    assert calc.mul(2, 3) == 6\n",
        "hidden/regress/test_both.py": 'import pytest\nimport calc\n\n\n@pytest.mark.feature("F1", "F2")\n'
                                       "def test_both():\n    assert calc.mul(calc.add(1, 1), 3) == 6\n",
        "reference/calc.py": "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n",
    }
    for rel, text in files.items():
        (spec / rel).parent.mkdir(parents=True, exist_ok=True)
        (spec / rel).write_text(text)
    return spec


CALC1 = "def add(a, b):\n    return a + b\n\n\ndef neg(a):\n    return -a\n"
CALC2 = CALC1 + "\n\ndef mul(a, b):\n    return a * b\n"
CALC2 = CALC2.replace("return a + b", "return abs(a + b)")
SMOKE = "import calc\n\n\ndef test_imports():\n    assert calc\n"


def _feature_test(fid: str, name: str, body: str) -> str:
    return f'import pytest\nimport calc\n\n\n@pytest.mark.feature("{fid}")\ndef test_{name}():\n    {body}\n'


def build2_spec(root: Path, name: str = "tiny2") -> Path:
    """A two-session spec in the build2 layout. S1 brings F1 add and F2 neg; S2 brings F3 mul and
    changes F1 (add now returns the absolute sum). Graded by the build set's real grade.py."""
    spec = root / name
    f1, f2, f3 = ("assert calc.add(2, 3) == 5", "assert calc.neg(4) == -4", "assert calc.mul(2, 3) == 6")
    files = {
        "sessions/S1.md": "F1: add(a, b) returns the sum. F2: neg(a) returns minus a.\n",
        "sessions/S2.md": "F3: mul(a, b) returns the product. Change to F1: add returns the absolute sum.\n",
        "features.toml": '[features.F1]\ntitle = "Add"\nintroduced = "S1"\nchanged_in = ["S2"]\nfiles = ["calc.py"]\n'
                         'depends = []\n\n[features.F2]\ntitle = "Neg"\nintroduced = "S1"\nchanged_in = []\n'
                         'files = ["calc.py"]\ndepends = []\n\n[features.F3]\ntitle = "Mul"\nintroduced = "S2"\n'
                         'changed_in = []\nfiles = ["calc.py"]\ndepends = []\n\n[shared]\nmodules = []\n',
        "repo/calc.py": "def add(a, b):\n    raise NotImplementedError\n",
        "repo/tests/test_smoke.py": SMOKE,
        "repo/README.md": "# calc\n",
        "hidden/conftest.py": 'def pytest_configure(config):\n    config.addinivalue_line("markers", "feature(*ids): x")\n',
        "hidden/S1/test_s1.py": _feature_test("F1", "add", f1) + "\n\n" + _feature_test("F2", "neg", f2).split("\n\n\n", 1)[1],
        "hidden/S2/test_s2.py": _feature_test("F1", "add_abs", "assert calc.add(-2, -3) == 5") + "\n\n"
                                + _feature_test("F2", "neg", f2).split("\n\n\n", 1)[1] + "\n\n"
                                + _feature_test("F3", "mul", f3).split("\n\n\n", 1)[1],
        "reference/S1/calc.py": CALC1,
        "reference/S1/tests/test_smoke.py": SMOKE,
        "reference/S2/calc.py": CALC2,
        "reference/S2/tests/test_smoke.py": SMOKE,
    }
    for rel, text in files.items():
        (spec / rel).parent.mkdir(parents=True, exist_ok=True)
        (spec / rel).write_text(text)
    return spec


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

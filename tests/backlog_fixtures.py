"""A tiny three-ticket backlog in the bench/backlog layout, for the backlog harness tests.

Seed: calc.add (seed feature seed-add). T01 adds mul; T02 changes T01 (mul returns the absolute
product); T03 adds neg and meets T01 without saying so (one cross test). Graded by the build set's
real grade.py. Not a test file.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT / "bench" / "backlog", ROOT / "bench" / "mini" / "runner"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

PRECEDENCE = ("Where a later ticket conflicts with an earlier one, the later ticket wins; "
              "every other earlier rule stands.")
SEED = "def add(a, b):\n    return a + b\n"
T01 = SEED + "\n\ndef mul(a, b):\n    return a * b\n"
T02 = SEED + "\n\ndef mul(a, b):\n    return abs(a * b)\n"
T03 = T02 + "\n\ndef neg(a):\n    return -a\n"
SMOKE = "import calc\n\n\ndef test_imports():\n    assert calc.add\n"
CONFTEST = 'def pytest_configure(config):\n    config.addinivalue_line("markers", "feature(*ids): x")\n'
HEAD = "import pytest\nimport calc\n\n"


def _test(fid: str, name: str, body: str, tags: list[str]) -> str:
    marks = ", ".join(f'"{f}"' for f in fid.split(","))
    lines = "".join(f"# {t}\n" for t in tags)
    return f"\n\n{lines}@pytest.mark.feature({marks})\ndef test_{name}():\n    {body}\n"


SEED_T = _test("seed-add", "add", "assert calc.add(2, 3) == 5", ["seed: calc.py"])
MUL_T = _test("T01", "mul", "assert calc.mul(2, 3) == 6", ["rule: T01.R1"])
ABS_T = _test("T02", "mul_abs", "assert calc.mul(-2, 3) == 6", ["rule: T02.R1"])
NEG_T = _test("T03", "neg", "assert calc.neg(4) == -4", ["rule: T03.R1"])
CROSS_T = _test("T01,T03", "neg_of_product", "assert calc.neg(calc.mul(2, 3)) == -6",
                ["rule: T01.R1", "rule: T03.R1"])
FEATURES = """[features.seed-add]
title = "Add"
seed = true
changed_in = []

[features.T01]
title = "Multiply"
kind = "additive"
changed_in = ["T02"]

[features.T02]
title = "Absolute product"
kind = "change"
changed_in = []

[features.T03]
title = "Negate"
kind = "interact"
changed_in = []
interacts = ["T01"]
"""


def backlog(root: Path, name: str = "B0") -> Path:
    """Write the backlog under root/name and return its folder."""
    b = root / name
    files = {
        "BACKLOG.md": f"# Backlog\n\nWork through tickets/ in order. {PRECEDENCE}\n",
        "tickets/T01.md": "# T01: Multiply\n\n- R1: mul(a, b) gives the product of its two inputs.\n",
        "tickets/T02.md": "# T02: Absolute product\n\n- R1: T01's mul now never returns a negative value.\n",
        "tickets/T03.md": "# T03: Negate\n\n- R1: neg(a) flips the sign.\n",
        "features.toml": FEATURES,
        "repo/calc.py": SEED,
        "repo/README.md": "# calc\n\nThe calc module adds two numbers together and returns their sum to the caller.\n",
        "repo/data/records.json": "[]\n",
        "repo/tests/test_smoke.py": SMOKE,
        "hidden/conftest.py": CONFTEST,
        "hidden/seed/test_seed.py": HEAD + SEED_T,
        "hidden/T01/test_t01.py": HEAD + SEED_T + MUL_T,
        "hidden/T02/test_t02.py": HEAD + SEED_T + MUL_T + ABS_T,
        "hidden/T03/test_t03.py": HEAD + SEED_T + MUL_T + ABS_T + NEG_T + CROSS_T,
    }
    for tid, body in (("T01", T01), ("T02", T02), ("T03", T03)):
        files[f"reference/{tid}/calc.py"] = body
        files[f"reference/{tid}/tests/test_smoke.py"] = SMOKE
    for rel, text in files.items():
        (b / rel).parent.mkdir(parents=True, exist_ok=True)
        (b / rel).write_text(text)
    return b

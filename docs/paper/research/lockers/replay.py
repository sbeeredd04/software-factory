"""Run python3 -IB replay.py to verify the six offline product snapshots."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# First failing line in the shared example (None if green), independent passes.
EXPECTED = {
    "base": (12, 0),
    "first": (12, 6),
    "changed": (19, 10),
    "stalled": (12, 6),
    "lake": (None, 12),
    "pine": (None, 12),
}


def replay(name):
    product = ROOT / name
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        shutil.copyfile(product / "release.py", Path(folder) / "release.py")
        shutil.copyfile(ROOT / "example.py", Path(folder) / "test_release.py")
        test = subprocess.run(
            [sys.executable, "-ESB", "-m", "unittest", "-q", "test_release"],
            cwd=folder, capture_output=True, text=True,
        )
    trace = re.search(r'test_release\.py", line (\d+), in test_release', test.stderr)
    line = int(trace[1]) if trace else None
    if "Ran 1 test " not in test.stderr or test.returncode != int(bool(line)) or (
        line and ("FAILED (failures=1)" not in test.stderr or "AssertionError" not in test.stderr)
    ):
        raise RuntimeError(f"{name} unexpected unittest result\n{test.stderr}")
    grade = subprocess.run(
        [sys.executable, "-IB", ROOT / "blind/check.py", product],
        capture_output=True, text=True,
    )
    counts = json.loads(grade.stdout)
    passes = counts["pass"]
    if counts["total"] != 12 or grade.returncode != int(passes < 12):
        raise RuntimeError(f"{name} unexpected grade {counts}")
    status = f"fails at line {line}" if line else "passes"
    print(f"{name:8} example {status:16} independent {passes:2}/12")
    return line, passes


if __name__ == "__main__":
    actual = {name: replay(name) for name in EXPECTED}
    if actual != EXPECTED:
        sys.exit(f"Replay mismatch. Expected {EXPECTED}")

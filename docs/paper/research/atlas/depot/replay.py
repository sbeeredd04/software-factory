"""Replay the depot CLI and both delivered suites. Exit zero for the recorded outcomes."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ERRORS = {
    "all_cancelled.receipt": "lots=2 crates=16\n",
    "mixed.receipt": "lots=4 crates=43\n",
}


def run(folder, *args):
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=folder,
        env={"PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1", "TMPDIR": str(folder)},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        timeout=100,
    )


def independent(folder, defect):
    result = run(folder, "-I", HERE / "check.py", ".")
    if result.returncode != int(defect) or not result.stdout:
        raise SystemExit(f"Unexpected checker exit {result.returncode}\n{result.stderr}")
    report = json.loads(result.stdout)
    rows = report["checks"]
    cases = {"empty", "all_ready", "all_cancelled", "mixed"}
    names = {f"{case}.{mode}" for case in cases for mode in ("receipt", "tags")}
    if len(rows) != 8 or {row["name"] for row in rows} != names:
        raise SystemExit("Expected all eight CLI checks exactly once")
    failed = {}
    for row in rows:
        if row["actual"]["status"] != 0 or not row["input_unchanged"]:
            raise SystemExit(f"Command error or input changed in {row['name']}")
        if not row["passed"]:
            expected, actual = row["expected"]["stdout"], row["actual"]["stdout"]
            failed[row["name"]] = actual
            print(f"  {row['name']} expected {expected!r}, got {actual!r}")
    if failed != (ERRORS if defect else {}) or report["passed"] != (not failed):
        raise SystemExit("CLI results differ from the recorded observations")
    print(f"  CLI {8 - len(failed)}/8 (exit {result.returncode}), tags 4/4, inputs unchanged 8/8")


def suite(folder, module, error=0):
    result = run(folder, "-m", "unittest", "-q", module)
    count = "1 test" if module == "test_dispatch" else "3 tests"
    markers = []
    if error:
        markers = [
            "FAIL: test_dispatch_receipt",
            rf"'lots=3 crates={error}\n' != 'lots=3 crates=12\n'",
        ]
    report = result.stderr.strip()
    if (
        result.returncode != int(bool(error))
        or not report.endswith("\nFAILED (failures=1)" if error else "\nOK")
        or f"Ran {count} in " not in report
        or not all(marker in report for marker in markers)
    ):
        raise SystemExit(f"Unexpected {module} result (exit {result.returncode})\n{report}")
    status = f"FAIL test_dispatch_receipt, expected 12 crates, got {error}" if error else "PASS"
    return f"{status} ({count}, exit {result.returncode})"


def replay(defect):
    print("Known defect" if defect else "Delivered app")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        shutil.copyfile(HERE / "depot.py", folder / "depot.py")
        shutil.copyfile(HERE / ("defect.py" if defect else "views.py"), folder / "views.py")
        shutil.copyfile(HERE / "accept.py", folder / "test_dispatch.py")
        print("  Ready lot", suite(folder, "test_dispatch"))
        independent(folder, defect)
        original = (HERE / "initial_tests.py").read_bytes()
        if original.count(b'"quantity": 0') != 1:
            raise SystemExit("Expected one cancelled lot with zero quantity")
        for name, qty in (("Initial", 0), ("Repair", 4), ("Complete", 9)):
            tests = original.replace(b'"quantity": 0', f'"quantity": {qty}'.encode())
            (folder / "test_app.py").write_bytes(tests)
            error = 12 + qty if defect and qty else 0
            print(f"  {name} (quantity {qty})", suite(folder, "test_app", error))


if __name__ == "__main__":
    replay(False)
    replay(True)

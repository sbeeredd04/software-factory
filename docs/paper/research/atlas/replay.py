"""Replay the Atlas app checks. Exit zero only for the recorded pattern of results."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = {"empty", "one-gallery", "return-visits", "exact-names"}
MISSES = {
    "return-visits/stops": "South\nEast\nSouth\nNorth\nEast\nSouth\n",
    "exact-names/stops": "Zürich\neast\nEast\n北 館\nZürich\neast\n",
}


def run(folder, *args):
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=folder,
        env={"PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1", "TMPDIR": str(folder)},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        timeout=150,
    )


def suite(folder, module, size, detect=False):
    result = run(folder, "-m", "unittest", "-q", module)
    report = result.stderr.strip()
    count = "1 test" if size == 1 else f"{size} tests"
    expected = []
    if detect:
        expected = [
            "FAIL: test_return_visit_keeps_first_stop_and_all_labels",
            "(command='stops')",
            r"'West\nEast\nWest\n' != 'West\nEast\n'",
        ]
    if (
        result.returncode != int(detect)
        or not report.endswith("\nFAILED (failures=1)" if detect else "\nOK")
        or f"Ran {count} in " not in report
        or not all(marker in report for marker in expected)
    ):
        raise SystemExit(f"Unexpected {module} result (exit {result.returncode})\n{report}")
    status = "FAIL on return visit (stops), as expected" if detect else "PASS"
    return f"{status} ({count}, exit {result.returncode})"


def independent(folder, initial):
    result = run(folder, "check.py", ".")
    if result.returncode not in (0, 1) or not result.stdout:
        raise SystemExit(f"Checker error (exit {result.returncode})\n{result.stderr}")
    report = json.loads(result.stdout)
    rows = report["checks"]
    names = {f"{case}/{mode}" for case in CASES for mode in ("stops", "count", "labels")}
    if len(rows) != 12 or {row["name"] for row in rows} != names:
        raise SystemExit("Expected all twelve Atlas checks exactly once")
    for row in rows:
        if row["status"] != 0 or row["stderr"] or not row["input_unchanged"]:
            raise SystemExit(f"Command error or input changed in {row['name']}")
    failed = {row["name"]: row["actual"] for row in rows if not row["passed"]}
    print(f"  CLI {len(rows) - len(failed)}/12 (exit {result.returncode})")
    for row in rows:
        if not row["passed"]:
            print(f"    {row['name']} expected {row['expected']!r}, got {row['actual']!r}")
    if (
        failed != (MISSES if initial else {})
        or report["passed"] != (not failed)
        or result.returncode != int(bool(failed))
    ):
        raise SystemExit("CLI results differ from the recorded observations")
    labels = sum(row["passed"] for row in rows if row["name"].endswith("/labels"))
    print(f"  Labels {labels}/4, inputs unchanged {len(rows)}/12")


def replay(name, implementation, tests, size):
    print(name)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        shutil.copyfile(HERE / "atlas.py", folder / "atlas.py")
        shutil.copyfile(HERE / implementation, folder / "displays.py")
        shutil.copyfile(HERE / "accept.py", folder / "test_route_acceptance.py")
        shutil.copyfile(HERE / tests, folder / "test_app.py")
        shutil.copyfile(HERE / "check.py", folder / "check.py")
        print("  Adjacent repeat", suite(folder, "test_route_acceptance", 1))
        independent(folder, implementation == "one.py")
        print("  App suite", suite(folder, "test_app", size))
        if implementation != "one.py":
            shutil.copyfile(HERE / "one.py", folder / "displays.py")
            detect = tests == "repaired_tests.py"
            print("  Same suite on one initial", suite(folder, "test_app", size, detect))


if __name__ == "__main__":
    replay("One initial", "one.py", "first_tests.py", 3)
    replay("One repair", "repaired.py", "repaired_tests.py", 4)
    replay("Two complete (unchanged)", "two.py", "first_tests.py", 3)

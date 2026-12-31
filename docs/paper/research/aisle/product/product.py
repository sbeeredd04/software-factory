"""Replay frozen Aisle products and cross the two standby policies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CROSSED = {"standby.single_kinds", "standby.mixed"}
FAILURE = {"A": "test_reports_in_export_order", "B": "test_standby_in_export_order"}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def replay(folder, implementation, policy):
    for source, name in [(implementation, "desk.py"), (policy, "test_desk.py")]:
        (folder / name).write_bytes((ROOT / source / name).read_bytes())

    def run(*args):
        return subprocess.run(
            [sys.executable, "-B", *args], cwd=folder, timeout=60, capture_output=True,
            env={"PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1", "TMPDIR": str(folder)},
        )

    label = f"{implementation} desk / {policy} checks"
    crossed = implementation != policy
    suite = run("-m", "unittest", "-q", "test_desk")
    total = 2 if policy == "BASE" else 3
    log = suite.stderr.decode()
    require(suite.returncode == int(crossed) and f"Ran {total} tests" in log, label + " suite")
    if crossed:
        require(f"FAIL: {FAILURE[policy]} " in log and "FAILED (failures=1)" in log,
                label + " unexpected suite failure")
    else:
        require(log.rstrip().endswith("OK"), label + " expected clean suite")

    grade = run("-I", ROOT / "blind/grade.py", folder, policy)
    report = json.loads(grade.stdout)
    expected = CROSSED if crossed else set()
    checks = report["checks"]
    require(len(checks) == (4 if policy == "BASE" else 8) and
            grade.returncode == int(crossed) and report["passed"] == (not crossed) and
            {c["name"] for c in checks if not c["passed"]} == expected and
            all(c["exit"] == 0 and c["input_unchanged"] and
                c["output_matches"] == (c["name"] not in expected) for c in checks),
            label + " unexpected independent result")

    detail = f"suite {total - crossed}/{total}, independent {len(checks) - len(expected)}/{len(checks)}"
    if policy in FAILURE:
        boundary = run("-I", ROOT / "blind/threshold.py", folder, policy)
        require(boundary.returncode == int(crossed) and
                boundary.stdout.decode().strip() == f"boundary {policy} {not crossed}",
                label + " unexpected boundary result")
        detail += ", boundary " + ("rejected" if crossed else "passed")
    if crossed:
        detail += f", expected failures {FAILURE[policy]}, " + ", ".join(sorted(expected))
    print(label, detail)


def main():
    pins = (ROOT / "SHA256SUMS").read_text().splitlines()
    paths = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/*.py")}
    for line in pins:
        digest, name = line.split()
        require(name in paths and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest,
                f"Invalid product bytes for {name}")
        paths.remove(name)
    require(len(pins) == 13 and not paths, "Unexpected product inventory")
    print(f"Verified {len(pins)} Python files by SHA-256")
    for policy in ("BASE", "PR", "A", "B"):
        with TemporaryDirectory() as tmp:
            replay(Path(tmp), policy, policy)
    for implementation, policy in (("B", "A"), ("A", "B")):
        with TemporaryDirectory() as tmp:
            replay(Path(tmp), implementation, policy)


if __name__ == "__main__":
    main()

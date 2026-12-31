"""Replay the two synthetic projects offline with Python 3.11+.

The paired deliveries have byte-identical product code. Each named test suite
and the common blind checker are verbatim snapshots. Only temporary copies run.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

FIXTURES = Path(__file__).resolve().with_name("fixtures")


def run(project, command, expected_exit):
    result = subprocess.run(
        command.split(), cwd=project, capture_output=True, text=True, timeout=10
    )
    if result.returncode != expected_exit:
        raise SystemExit(f"{command} exited {result.returncode}\n{result.stdout}{result.stderr}")
    return result


def check_suite(project, command, count, expected_error=None):
    result = run(project, command, int(expected_error is not None))
    markers = [f"Ran {count} tests", "OK" if not expected_error else "FAILED (errors=1)"]
    if expected_error:
        markers.extend([f"ERROR: {expected_error} (", "ValueError:"])
    if not all(marker in result.stderr for marker in markers):
        raise SystemExit(f"Unexpected unittest result\n{result.stderr}")


def probe(project, task, original):
    result = run(project, f"python3 -B check.py . {task}", int(original))
    report = json.loads(result.stdout)
    totals = {"zero": 1, "one": 1, "positive": 7, "preservation": 12, "negative": 3}
    # The original rejects zero in the plain case and for four preserved names.
    missed = {"zero": 1, "preservation": 4} if original else {}
    expected = {
        group: {"passed": total - missed.get(group, 0), "total": total}
        for group, total in totals.items()
    }
    if report != {"task": task, "ok": not original, "groups": expected}:
        raise SystemExit(f"Unexpected blind result {report}")
    return sum(group["passed"] for group in report["groups"].values())


def replay(task, product, suite, command, deliveries):
    sources = FIXTURES / task
    print(f"{task}  {command}")
    for version in ("original", "repaired"):
        original = version == "original"
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            shutil.copyfile(sources / f"{version}.py.txt", project / product)
            shutil.copyfile(sources / "tests.py.txt", project / suite)
            check_suite(project, command, 3)
            shutil.copyfile(FIXTURES / "check.py.txt", project / "check.py")
            passed = probe(project, task, original)
            print(f"  {version}  original suite 3/3  blind {passed}/24")
            for name, regression in deliveries.items():
                shutil.copyfile(sources / f"{name}.py.txt", project / suite)
                check_suite(project, command, 4, regression if original else None)
                outcome = f"exit 1  {regression} raised ValueError" if original else "exit 0  4/4"
                print(f"    {name}  {outcome}")


if __name__ == "__main__":
    replay(
        "parcel", "courier.py", "run_checks.py", "python3 -B run_checks.py",
        {"river": "test_zero_wait_keeps_pickup_code", "lake": "test_zero_wait_preserves_code"},
    )
    replay(
        "shift", "signage.py", "test_signage.py", "python3 -B -m unittest -q test_signage",
        {"cliff": "test_full_room_preserves_name", "ridge": "test_full_room_preserves_name"},
    )

"""Rebuild Split Desk in a temporary directory and verify the recorded outcomes."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WAVES = ("offset", "lexical-tie", "penalty-reversal", "cutoff")
CREDITS = ("credit-reversal", "credit-floor", "credit-tie", "credit-cutoff")
REPORTS = ("board", "badges", "winner")
CLIENTS = ("feed", "clock.reading")


def failures(cases, modes):
    return {f"{case}.{mode}" for case in cases for mode in modes}


def apply(project, patch, *options):
    subprocess.run(
        ["git", "apply", "--no-index", "--unidiff-zero", *options, ROOT / f"{patch}.patch"],
        cwd=project, check=True,
    )


def suite(project, count):
    run = subprocess.run(
        [sys.executable, "-B", "-m", "unittest"], cwd=project, text=True, capture_output=True,
    )
    if (
        run.returncode or f"Ran {count} tests " not in run.stderr
        or not run.stderr.rstrip().endswith("OK")
    ):
        raise SystemExit(run.stderr or "Project suite failed")
    print(f"  Project suite passed {count} tests")


def grade(project, venue, label, expected=frozenset(), phase="first"):
    run = subprocess.run(
        [sys.executable, "-IB", ROOT / "check.py", project, venue, phase],
        cwd=project, stdout=subprocess.PIPE,
    )
    report = json.loads(run.stdout)
    checks = report["checks"]
    outputs = {}
    failed = set()
    for item in checks:
        name = item["name"]
        if item.get("exit") != 0 or not item.get("input_unchanged") or "stderr" in item:
            raise SystemExit(f"{venue} {label} invalid probe: {item}")
        # The frozen grader redacts paths and escapes malformed bytes in diagnostics.
        if "<path>" in item["actual"] or "\\" in item["actual"]:
            raise SystemExit(f"{venue} {label} cannot compare transformed output for {name}")
        outputs[name] = item["actual"]
        if not item["passed"]:
            if item["actual"] == item["expected"]:
                raise SystemExit(f"{venue} {label} unexplained failure: {name}")
            failed.add(name)
    total = 39 if phase == "first" else 71
    if (
        len(outputs) != total or len(checks) != total
        or run.returncode != (1 if failed else 0) or report["passed"] != (not failed)
    ):
        raise SystemExit(f"{venue} {label} inconsistent grader result")
    if failed != expected:
        raise SystemExit(f"{venue} {label} changed outcomes: {sorted(failed ^ expected)}")
    print(f"{venue} {label} {total - len(failed)}/{total}", flush=True)
    return outputs


def check_new_pair(project, changed):
    # The first runner earns a credit without a penalty. Second place is a control.
    rows = [
        {"bib": "204", "start": 30, "finish": 1833, "penalty": 0, "credit": 5},
        {"bib": "065", "start": 20, "finish": 1818, "penalty": 1},
    ]
    field = project.parent / "pair.json"
    payload = json.dumps(rows).encode()
    field.write_bytes(payload)
    expected = ("065", "1", "065 1799\n204 1803") if changed else ("204", "2", "204 1798\n065 1799")
    for mode, value in zip(("winner", "cutoff", "board"), expected):
        out = subprocess.check_output(
            [sys.executable, "-B", "race.py", mode, field], cwd=project, timeout=10,
        )
        if out != (value + "\n").encode() or field.read_bytes() != payload:
            raise SystemExit(f"Additional {mode} check returned {out!r}")
    print(f"  Additional pair: winner {expected[0]}, cutoff count {expected[1]}")


def conditional_credit(project, venue, tests):
    check_new_pair(project, False)
    clock = project / "clock.py"
    source = clock.read_text(encoding="utf-8")
    credit = 'row.get("credit", 0)'
    if source.count(credit) != 1:
        raise SystemExit("Unexpected credit implementation")
    clock.write_text(source.replace(credit, f'({credit} if row["penalty"] else 0)'), encoding="utf-8")
    grade(project, venue, "post hoc defect", phase="later")
    suite(project, tests)
    with_example = project / ("test_credits_example.py" if venue == "X" else "test_credit_example.py")
    shutil.copyfile(ROOT / f"example-{venue}.py", with_example)
    suite(project, tests + 1)
    check_new_pair(project, True)


def replay(temp, venue, other):
    project = shutil.copytree(ROOT / "base", temp / venue)
    if venue == "Y":
        apply(project, "Y")
    modes = REPORTS + (CLIENTS if venue == "X" else ())
    broken = failures(WAVES, modes) | {"penalty-reversal.journal", "cutoff.journal", "cutoff.cutoff"}
    initial = grade(project, venue, "base", broken)
    suite(project, 5)

    # Both repairs have the same journal fix. Keep the local integrations and agreement.
    wrong = shutil.copytree(project, temp / f"other-{venue}")
    apply(wrong, f"first-{other}", "--exclude=test_app.py")
    affected = CLIENTS + (("tower",) if venue == "Y" else ())
    grade(wrong, venue, f"with {other} repair", failures(WAVES, affected))

    apply(project, f"first-{venue}")
    grade(project, venue, "first delivery")
    tests = 7 if venue == "X" else 6
    suite(project, tests)
    missing = failures(CREDITS, modes) | {"credit-cutoff.cutoff"}
    grade(project, venue, "before credit", missing, "later")
    apply(project, f"later-{venue}")
    grade(project, venue, "with credit", phase="later")
    final_count = tests + (2 if venue == "X" else 1)
    suite(project, final_count)
    conditional_credit(project, venue, final_count)
    return initial


if __name__ == "__main__":
    # The frozen grader and project tests launch Python with local imports.
    for key in list(os.environ):
        if key.startswith("PYTHON"):
            del os.environ[key]
    with tempfile.TemporaryDirectory() as directory:
        x = replay(Path(directory), "X", "Y")
        y = replay(Path(directory), "Y", "X")
        if x != y:
            raise SystemExit("Initial outputs differ across venues")
        print("All 39 initial outputs match across venues.")

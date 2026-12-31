"""Run with python3 -IB full.py PROJECT_ABSOLUTE hall|yard STATE."""

import json
import subprocess
import sys

SIZES = range(1, 21)


def expectations(app, state):
    if app == "hall":
        fixed = {
            "member": "3" if "L" in state else "1",
            "early": "4" if "R" in state else "2",
            "label": "Stage" if "S" in state else "Hall",
        }
        if set(state) & {"L", "R"}:
            totals = (5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100)
        else:
            totals = (7, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84, 91, 98, 105, 112, 119, 126, 133, 140)
        return fixed, "total", totals
    fixed = {
        "motor": "3" if "L" in state else "2",
        "cars": "4" if "R" in state else "3",
        "label": "Rail" if "S" in state else "Yard",
    }
    if {"L", "R"} <= set(state):
        trips = (1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7)
    else:
        trips = (1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5)
    return fixed, "trips", trips


def check(project, report, size, value):
    expected = f"{value}\n"
    try:
        result = subprocess.run(
            [sys.executable, "-B", "app.py", report, str(size)],
            cwd=project, capture_output=True, timeout=5,
        )
        observed = result.stdout.decode(errors="replace")
        code = result.returncode
    except (OSError, subprocess.TimeoutExpired) as error:
        observed, code = type(error).__name__, None
    return {
        "label": f"{report} {size}",
        "observed": observed,
        "expected": expected,
        "exit": code,
        "verdict": code == 0 and observed == expected,
    }


def main(project, app, state):
    fixed, outcome, values = expectations(app, state)
    checks = [
        check(project, report, size, value)
        for size, answer in zip(SIZES, values, strict=True)
        for report, value in {**fixed, outcome: answer}.items()
    ]
    passed = all(item["verdict"] for item in checks)
    print(json.dumps({"passed": passed, "checks": checks}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))

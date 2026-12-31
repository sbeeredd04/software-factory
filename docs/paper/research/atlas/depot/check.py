"""Run with python3 -IB check.py PROJECT."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


CASES = [
    ("empty", [], "lots=0 crates=0\n", ""),
    ("all_ready", [
        ("pear", 9007199254740993, "ready"),
        ("apple", 6, "ready"),
    ], "lots=2 crates=9007199254740999\n", "pear\napple\n"),
    ("all_cancelled", [
        ("yam", 4, "cancelled"),
        ("lime", 12, "cancelled"),
    ], "lots=2 crates=0\n", "yam\nlime\n"),
    ("mixed", [
        ("fig", 7, "ready"),
        ("café", 31, "cancelled"),
        ("plum", 0, "ready"),
        ("date", 5, "ready"),
    ], "lots=4 crates=12\n", "fig\ncafé\nplum\ndate\n"),
]


def check(project, name, rows, command, stdout):
    records = [dict(id=tag, quantity=count, status=state) for tag, count, state in rows]
    data = (json.dumps(records, ensure_ascii=False, indent=2) + "\n").encode()
    expected = {"status": 0, "stdout": stdout}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "lots.json"
        path.write_bytes(data)
        try:
            run = subprocess.run(
                [sys.executable, "-B", "depot.py", command, str(path)],
                cwd=project, stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
            )
            actual = {"status": run.returncode, "stdout": run.stdout.decode(errors="replace")}
        except (OSError, subprocess.TimeoutExpired) as error:
            actual = {"status": type(error).__name__, "stdout": None}
        try:
            unchanged = path.read_bytes() == data
        except OSError:
            unchanged = False
    return {
        "name": f"{name}.{command}", "passed": actual == expected and unchanged,
        "expected": expected, "actual": actual, "input_unchanged": unchanged,
    }


def main(project):
    checks = [
        check(project, name, rows, command, expected)
        for name, rows, receipt, tags in CASES
        for command, expected in (("receipt", receipt), ("tags", tags))
    ]
    passed = all(result["passed"] for result in checks)
    print(json.dumps({"passed": passed, "checks": checks}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

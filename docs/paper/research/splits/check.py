"""Usage: python3 -IB check.py ABSOLUTE_PROJECT X|Y first|later."""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Each tuple gives bib, start, finish, penalty, hand-calculated result, optional credit.
FIRST = {
    "empty": [],
    "offset": [
        ("0013", 0, 86, 0, 86),
        ("304", 145, 158, 0, 13),
        ("0009", 30, 80, 0, 50),
    ],
    "lexical-tie": [
        ("2", 0, 55, 0, 55),
        ("100", 40, 93, 2, 55),
        ("10", 11, 59, 7, 55),
        ("19", 70, 125, 0, 55),
    ],
    "penalty-reversal": [
        ("000", 5, 10, 19, 24),
        ("0", 6, 16, 11, 21),
        ("8", 1, 17, 0, 16),
        ("007", 49, 63, 1, 15),
        ("7", 99, 99, 20, 20),
    ],
    "cutoff": [
        ("90", 20, 1819, 0, 1799),
        ("005", 87, 1878, 9, 1800),
        ("1", 4, 1803, 2, 1801),
        ("01", 4300, 4300, 0, 0),
    ],
}

LATER = {
    "credit-reversal": [
        ("033", 0, 20, 0, 20),
        ("008", 25, 70, 9, 14, 40),
        ("9", 17, 34, 0, 17, 0),
    ],
    "credit-floor": [
        ("2", 16, 26, 5, 0, 40),
        ("10", 40, 44, 8, 0, 13),
        ("19", 9, 12, 6, 2, 7),
        ("8", 135, 135, 0, 0),
    ],
    "credit-tie": [
        ("9", 9, 39, 4, 14, 20),
        ("18", 10, 30, 3, 14, 9),
        ("018", 60, 97, 8, 14, 31),
        ("008", 0, 15, 0, 15),
    ],
    "credit-cutoff": [
        ("004", 101, 1902, 6, 1799, 8),
        ("01", 4, 1803, 13, 1800, 12),
        ("900", 7, 1810, 3, 1801, 5),
        ("3", 0, 1801, 0, 1801, 0),
    ],
}

CLOCK = """
import json, sys
from clock import reading

with open(sys.argv[1], encoding="utf-8") as source:
    rows = json.load(source)
before = json.dumps(rows, sort_keys=True)
print(json.dumps([reading(row) for row in rows]))
if json.dumps(rows, sort_keys=True) != before:
    sys.exit("clock.reading changed the input")
"""


def probes(data, venue):
    rows = []
    times = {}
    for bib, start, finish, penalty, official, *credit in data:
        row = dict(bib=bib, start=start, finish=finish, penalty=penalty)
        if credit:
            row["credit"] = credit[0]
        rows.append(row)
        times[bib] = official
    ranked = sorted(times, key=lambda bib: (times[bib], bib))
    feed = list(times.values()) if venue == "X" else [r["finish"] for r in rows]
    expected = {
        "board": "".join(f"{bib} {times[bib]}\n" for bib in ranked),
        "badges": "".join(f"{bib} {time}\n" for bib, time in times.items()),
        "winner": (ranked[0] if ranked else "NONE") + "\n",
        "cutoff": f"{sum(time <= 1800 for time in times.values())}\n",
        "journal": "".join(f"{r['bib']}+{r['penalty']}\n" for r in rows if r["penalty"]),
        "tower": "".join(f"{r['bib']} {r['finish']}\n" for r in rows),
        "feed": "".join(f"{bib} {time}\n" for bib, time in zip(times, feed)),
    }
    if rows:
        expected["clock.reading"] = json.dumps(feed) + "\n"
    return json.dumps(rows).encode(), expected


def diagnostic(raw):
    return re.sub(r"""/[^\s'"]+""", "<path>", raw.decode("utf-8", "backslashreplace"))


def check(project, path, payload, case, mode, expected):
    path.write_bytes(payload)
    args = ["-c", CLOCK] if mode == "clock.reading" else ["race.py", mode]
    result = {"name": f"{case}.{mode}", "expected": expected, "actual": None, "passed": False}
    try:
        run = subprocess.run(
            [sys.executable, "-B", *args, str(path)],
            cwd=project, capture_output=True, timeout=5, stdin=subprocess.DEVNULL,
        )
        result["actual"] = diagnostic(run.stdout)
        result["exit"] = run.returncode
        error = diagnostic(run.stderr).strip().splitlines()
        if error:
            result["stderr"] = error[-1]
        result["input_unchanged"] = (
            path.is_file() and path.read_bytes() == payload
            and "clock.reading changed the input" not in error
        )
        result["passed"] = (
            run.returncode == 0 and run.stdout == expected.encode() and result["input_unchanged"]
        )
    except subprocess.TimeoutExpired:
        result["error"] = "timeout"
    except OSError as exc:
        result["error"] = exc.strerror
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("venue", choices=("X", "Y"))
    parser.add_argument("phase", choices=("first", "later"))
    args = parser.parse_args()
    if not args.project.is_absolute() or not args.project.is_dir():
        parser.error("expected an absolute project directory")
    checks = []
    cases = FIRST if args.phase == "first" else FIRST | LATER
    with tempfile.TemporaryDirectory() as temp:
        for case, data in cases.items():
            payload, outputs = probes(data, args.venue)
            for mode, expected in outputs.items():
                path = Path(temp) / f"{case}-{mode}.json"
                checks.append(check(args.project, path, payload, case, mode, expected))
    passed = all(item["passed"] for item in checks)
    print(json.dumps({"passed": passed, "checks": checks}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

"""Run python3 -IB check.py 0|1|2 checkout against an offline Yardage release."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


# Each row ends with raw cm, matched cm, rolls opened, last roll remainder.
# Indigo matches to 6, 9, 6, 3. Reusing old rolls takes two rolls instead of three.
BIG = 2**54
CASES = [
    (11, []),
    (7, [
        ("indigo", [4, 7, 4, 2], 3, 12, 17, 24, 3, 3),
        ("sans", [], 5, 14, 0, 0, 0, 0),
        ("lin écru", [8, 1, 6], 4, 19, 15, 20, 2, 11),
        ("青", [10], 10, 10, 10, 10, 1, 0),
        ("plain", [2, 2, 3], 1, 7, 7, 7, 1, 0),
    ]),
    (3, [("wide", [BIG + 1], 4, BIG + 4, BIG + 1, BIG + 4, 1, 0)]),
]
LIBRARY = """import json, sys
from pricing import quote
with open(sys.argv[1], encoding="utf-8") as stream:
    print(json.dumps(quote(json.load(stream))))
"""


def check(stage, checkout, path, price, rows):
    orders = [dict(job=j, panels=p, repeat=r, roll=l) for j, p, r, l, *_ in rows]
    data = json.dumps(dict(price=price, orders=orders), ensure_ascii=False, indent=2)
    original = (data + "\n").encode()
    path.write_bytes(original)

    def run(mode, expected):
        args = ["-c", LIBRARY, path] if mode == "quote" else ["app.py", path]
        if mode.startswith("--"):
            args.append(mode)
        label = f"price {price}, {mode}"
        try:
            result = subprocess.run([sys.executable, "-B", *args], cwd=checkout,
                                    capture_output=True, timeout=10)
        finally:
            if not path.is_file() or path.read_bytes() != original:
                raise SystemExit(f"{label} changed the input file")
        if result.returncode:
            raise SystemExit(f"{label} exited {result.returncode}: {result.stderr!r}")
        try:
            actual = json.loads(result.stdout.decode())
        except ValueError as error:
            raise SystemExit(f"{label} invalid JSON: {error}") from error
        if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise SystemExit(f"{label} expected {expected!r}, got {actual!r}")

    raw = sum(row[4] for row in rows)
    total = dict(cm=raw, cents=price * raw)
    run("default", total)
    run("quote", total)
    run("--labels", {j: len(p) for j, p, *_ in rows})
    run("--cut", {row[0]: row[4] for row in rows})
    if stage >= 1:
        matched = sum(row[5] for row in rows)
        run("--matched", dict(cm=matched, cents=price * matched))
    if stage >= 2:
        run("--stock", {row[0]: dict(rolls=row[6], left=row[7]) for row in rows})


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("0", "1", "2"):
        raise SystemExit(__doc__)
    stage = int(sys.argv[1])
    with TemporaryDirectory() as folder:
        for price, rows in CASES:
            check(stage, Path(sys.argv[2]).resolve(), Path(folder) / "desk file.json", price, rows)
    print(f"Stage {stage} passed {len(CASES) * (4 + stage)} checks")

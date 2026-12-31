"""Independent byte-level acceptance checks for the two Rivet commands."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

# Rows are (sku, qty, pack). Expected answers are literal, independent of bins.py.
CASES = (
    ("empty", [], "", ""),
    ("zero", [("000", 0, 8)], "000 0\n", "000 0\n"),
    (
        "order",
        [("Z-8", 1, 12), ("002", 15, 4), ("02", 11, 10), ("Å-1", 7, 1)],
        "Z-8 1\n002 4\n02 2\nÅ-1 7\n",
        "Z-8 1\n002 15\n02 11\nÅ-1 7\n",
    ),
    (
        "boundary",
        [("below", 11, 6), ("exact", 12, 6), ("above", 13, 6)],
        "below 2\nexact 2\nabove 3\n",
        "below 11\nexact 12\nabove 13\n",
    ),
    (
        "precision",
        [("large", 18014398509481985, 2)],
        "large 9007199254740993\n",
        "large 18014398509481985\n",
    ),
)


def check(name, actual, expected, failure="failed"):
    passed = actual == expected
    return dict(name=name, actual=actual, expected=expected, passed=passed,
                status="passed" if passed else failure)


def exercise(project, path, name, original, mode, expected):
    path.write_bytes(original)
    label = f"{name}.{mode}"
    try:
        result = subprocess.run(
            [sys.executable, "-B", "rivet.py", mode, str(path)],
            cwd=project, stdin=subprocess.DEVNULL, capture_output=True, timeout=5,
        )
    except subprocess.TimeoutExpired:
        yield check(label + ".exit", "timeout", 0, "command_error")
    except OSError as error:
        yield check(label + ".exit", error.strerror, 0, "command_error")
    else:
        yield check(label + ".exit", result.returncode, 0, "command_error")
        if result.returncode == 0:
            # surrogateescape preserves arbitrary output bytes, including invalid UTF-8.
            yield check(label + ".stdout", result.stdout.decode("utf-8", "surrogateescape"), expected)

    try:
        contents = path.read_bytes()
    except OSError as error:
        yield check(label + ".input", error.strerror, "unchanged")
    else:
        yield check(label + ".input", contents == original, True)


def main():
    checks = []
    try:
        if len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
            raise ValueError("Provide an absolute project directory")
        project = Path(sys.argv[1])
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            for name, rows, cartons, pick in CASES:
                data = [dict(sku=sku, qty=qty, pack=pack) for sku, qty, pack in rows]
                original = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
                for mode, expected in (("cartons", cartons), ("pick", pick)):
                    path = Path(tmp) / f"{name}-{mode}.json"
                    checks.extend(exercise(project, path, name, original, mode, expected))
    except (ValueError, OSError) as error:
        checks.append(check("grader", str(error), None, "error"))

    states = {item["status"] for item in checks}
    status = next(s for s in ("error", "command_error", "failed", "passed") if s in states)
    passed = status == "passed"
    print(json.dumps(dict(passed=passed, status=status, checks=checks), sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

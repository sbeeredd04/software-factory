"""Check Atlas through its public CLI. Run with python3 -B check.py PATH."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

# Each fixture declares its own first-appearance order independently of the CLI.
CASES = (
    ("empty", (), ()),
    (
        "one-gallery",
        (("007", "Oak", "West"), ("003", "Elm", "West"), ("010", "Ash", "West")),
        ("West",),
    ),
    (
        "return-visits",
        (
            ("090", "Blue Hour", "South"),
            ("002", "Glass", "East"),
            ("031", "Morning", "South"),
            ("006", "Stone", "North"),
            ("040", "Horizon", "North"),
            ("011", "Rain", "East"),
            ("001", "Sunset", "South"),
        ),
        ("South", "East", "North"),
    ),
    (
        "exact-names",
        (
            ("0008", "雪", "Zürich"),
            ("0004", "Étude", "east"),
            ("0012", "L’été", "East"),
            ("0002", "風景", "北 館"),
            ("0009", "Día", "Zürich"),
            ("0001", "Nuit", "east"),
        ),
        ("Zürich", "east", "East", "北 館"),
    ),
)


def check(project, directory, case, command, source, expected):
    path = directory / f"{case}-{command}.json"
    path.write_bytes(source)
    try:
        result = subprocess.run(
            [sys.executable, "-B", "atlas.py", command, str(path)],
            cwd=project,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
        )
        status, stdout, stderr = result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired as error:
        status, stdout, stderr = 124, error.stdout or b"", b"command timed out"
    except OSError as error:
        status, stdout, stderr = 127, b"", str(error).encode("utf-8")

    try:
        unchanged = path.read_bytes() == source
    except OSError:
        unchanged = False

    return {
        "name": f"{case}/{command}",
        "status": status,
        "expected": expected,
        "actual": stdout.decode("utf-8", errors="replace"),
        "stderr": stderr.decode("utf-8", errors="replace").replace(str(directory), "<tmp>"),
        "input_unchanged": unchanged,
        "passed": status == 0 and stdout == expected.encode("utf-8") and unchanged,
    }


def main(project):
    checks = []
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary).resolve()
        for case, rows, galleries in CASES:
            works = [
                {"id": identifier, "title": title, "gallery": gallery}
                for identifier, title, gallery in rows
            ]
            source = json.dumps(works, ensure_ascii=False, indent=2).encode("utf-8")
            outputs = {
                "stops": "".join(f"{gallery}\n" for gallery in galleries),
                "count": f"works={len(rows)} galleries={len(galleries)}\n",
                "labels": "".join(f"{identifier} | {title}\n" for identifier, title, _ in rows),
            }
            for command, expected in outputs.items():
                checks.append(check(project, directory, case, command, source, expected))

    passed = all(item["passed"] for item in checks)
    print(json.dumps({"checks": checks, "passed": passed}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]).resolve()))

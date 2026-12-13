"""Check a database file: run the doctor and print how many rows each table holds.

    python scripts/check_fixture.py [DB]

Exits 1 when the doctor finds a problem. Used after rebuilding data/lockbay.db.
"""
from __future__ import annotations

import contextlib
import io
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lockbay import cli  # noqa: E402


def table_counts(path: Path) -> list[tuple[str, int]]:
    conn = sqlite3.connect(str(path))
    try:
        names = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return [(name, conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]) for name in names]
    finally:
        conn.close()


def doctor(path: Path) -> list[str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(["--db", str(path), "doctor"])
    if code != 0:
        return [f"doctor failed with exit code {code}"]
    return out.getvalue().splitlines()


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else ROOT / "data" / "lockbay.db"
    if not path.exists():
        print(f"no file {path}")
        return 1
    for name, count in table_counts(path):
        print(f"{name:20} {count:6}")
    problems = doctor(path)
    print("doctor: " + "; ".join(problems))
    return 0 if problems == ["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

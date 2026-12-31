"""Run python3 -B legacy.py BASE FINAL against two Transect app directories."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def check(label, actual, expected):
    if actual != expected:
        raise SystemExit(f"FAIL {label} expected {expected!r}, got {actual!r}")


def replay(base, final, root):
    def cli(action, *args, reject=False):
        cmd = [sys.executable, "-B", app / "survey.py", action, root, *args]
        result = subprocess.run(cmd, capture_output=True, cwd=root.parent, timeout=15)
        if reject:
            check("job conflict rejected", result.returncode > 0, True)
            check("job conflict output", result.stdout, b"")
            return
        if result.returncode:
            raise SystemExit(f"FAIL {action} {args} exited {result.returncode} {result.stderr!r}")
        return json.loads(result.stdout) if result.stdout else None

    def receipts():
        uri = (root / "survey.sqlite").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            return db.execute(
                "SELECT seq, job, rid, CAST(slip AS BLOB) FROM dispatch ORDER BY seq"
            ).fetchall()

    day = "2026-06-17"
    app = base
    cli("init")
    cli("site", "H7", "Fen", "open")
    cli("site", "K2", "Dune", "restricted")
    cli("add", "r9", "H7", day, 'réséda "or"', "0")
    cli("add", "r3", "K2", day, "tern", "5")
    staff = cli("staff", day)
    first = cli("publish", "r9", "z")
    second = cli("publish", "r3", "a")
    sent = receipts()
    check("base receipt count", len(sent), 2)

    app = final
    cli("init")
    check("reopened lookup", cli("lookup", "H7"), ["Fen", False])
    check("old outbox", cli("outbox"), [first, second])
    check("reopened receipts", receipts(), sent)
    cli("site", "H7", "Reed Bay", "restricted")
    fresh = cli("publish", "r9", "new")
    check("new job immediately after edit", fresh, dict(first, place="Reed Bay"))
    issued = receipts()
    check("appended receipt count", len(issued), 3)
    check("original receipt bytes", issued[:2], sent)
    cli("add", "r5", "H7", "2026-06-18", "reed", "1")
    check("new reading", cli("staff", "2026-06-18"), [["r5", "H7", "Reed Bay", True, "reed", 1]])
    cli("site", "H7", "Creek", "restricted")
    cli("reindex")
    cli("init")
    check("refreshed lookup", cli("lookup", "H7"), ["Creek", True])
    check("historical staff", cli("staff", day), staff)
    check("old job replay", cli("publish", "r9", "z"), first)
    check("new job replay", cli("publish", "r9", "new"), fresh)
    cli("publish", "r3", "z", reject=True)
    check("outbox order and retries", cli("outbox"), [first, second, fresh])
    check("all receipt bytes", receipts(), issued)
    print("PASS legacy CLI, historical staff, live dispatch, replay, conflicts and receipt bytes")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with TemporaryDirectory() as tmp:
        replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp).resolve() / "ledger")

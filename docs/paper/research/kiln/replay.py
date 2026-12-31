"""Replay both pottery suites with their own board and the other board."""

import json
import subprocess
import sys
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

FIXTURES = Path(__file__).resolve().parent / "fixtures"
CROSSED_FAILURES = {
    "basalt": {"test_board_in_submission_order", "test_board_only_maps_refire_for_display"},
    "ochre": {"test_board_shows_finishes_in_order_without_refire"},
}


def shared_code(side):
    source = (FIXTURES / side / "studio.py").read_bytes()
    reader, rest = source.split(b"def board(tickets):")
    return reader, rest.split(b"def count(tickets):")[1]


def check_reports(app, board):
    archive = app / "archive/queue.json"
    rows = json.loads(archive.read_bytes())
    ordinary = [row for row in rows if row["finish"] != "refire"]
    historical = [row for row in rows if row["finish"] == "refire"]
    middle = "R14 glaze 2\n" if board == "basalt" else ""
    cases = [
        (archive, rows, f"B07 bisque 3\n{middle}G12 glaze 2\n"),
        (app / "ordinary.json", ordinary, "B07 bisque 3\nG12 glaze 2\n"),
        (app / "historical.json", historical, middle),
    ]
    for path, tickets, expected in cases:
        if path != archive:
            path.write_text(json.dumps(tickets), encoding="utf-8")
        original = path.read_bytes()
        total = f"jobs={len(tickets)} pieces={sum(row['pieces'] for row in tickets)}\n"
        reports = []
        for command, want in (("board", expected), ("count", total)):
            got = subprocess.check_output(
                [sys.executable, "-EsB", "tickets.py", command, path], cwd=app, timeout=5
            )
            if path.read_bytes() != original:
                raise SystemExit(f"{board} {command} changed {path.name}")
            if got != want.encode():
                raise SystemExit(f"{board} {path.name} {command} expected {want!r}, got {got!r}")
            reports.extend(got.decode().splitlines())
        if path == archive:
            print(f"{board} archive", *reports, sep=" | ")


def check_suite(app, side, board):
    run = subprocess.run(
        [sys.executable, "-EsB", "-m", "unittest", "-v"],
        cwd=app, capture_output=True, text=True, timeout=10,
    )
    lines = run.stderr.splitlines()
    passed = sum(line.endswith(" ... ok") for line in lines)
    failed = {line.split()[1] for line in lines if line.startswith("FAIL: ")}
    expected = CROSSED_FAILURES[side] if side != board else set()
    summary = f"FAILED (failures={len(expected)})" if expected else "OK"
    if (run.returncode != int(bool(expected)) or failed != expected
            or passed + len(failed) != 6 or not run.stderr.rstrip().endswith(summary)):
        raise SystemExit(f"Unexpected {side} suite result on {board}\n{run.stderr}")
    failures = " | failed " + ", ".join(sorted(failed)) if failed else ""
    print(f"{side} tests on {board} board | {passed}/6 passed{failures}")


def main():
    if shared_code("basalt") != shared_code("ochre"):
        raise SystemExit("The implementations differ outside board().")
    with TemporaryDirectory() as directory:
        app = Path(directory).resolve()
        (app / "archive").mkdir()
        copyfile(FIXTURES / "queue.json", app / "archive/queue.json")
        copyfile(FIXTURES / "tickets.py", app / "tickets.py")
        for side, other in (("basalt", "ochre"), ("ochre", "basalt")):
            copyfile(FIXTURES / side / "suite.py", app / "test_app.py")
            for board in (side, other):
                copyfile(FIXTURES / board / "studio.py", app / "studio.py")
                if side == board:
                    check_reports(app, board)
                check_suite(app, side, board)


if __name__ == "__main__":
    main()

"""Reconstruct the Sundial revisions and exercise the supported return path."""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def record():
    offers = {r["ticket"]: r for r in rows("offers.csv")}
    assert set(offers) == {"display", "stubs", "emit"}
    assert offers["display"]["head"] == offers["emit"]["base"]
    assert {k for k, v in offers.items() if v["sealed"] == "1"} == {"display", "stubs"}
    events = {r["event"]: int(r["us"]) for r in rows("events.csv")}
    calls = rows("calls.csv")
    assert all(r["status"] == "0" for r in calls)
    assert all(r["result"] == ("skipped" if r["check"] == "lint" else "pass")
               and r["verdict"] == "pass" for r in rows("checks.csv"))
    assert any(r["ticket"] == "emit" and r["check"] == "regress display/examples/accept-display.py"
               for r in rows("checks.csv"))

    def action(name, key):
        (value,) = [int(r[key]) for r in calls if r["action"] == name]
        return value

    assert events["prepare checked"] < action("seal display", "end_us") < events["emit approved"]
    assert events["emit approved"] < action("begin emit", "start_us") < events["switch launch"]
    for stage in ("prepare", "switch"):
        start = events[stage + " launch"]
        finish = events[stage + " join"]
        cursor = start
        elapsed = 0
        selected = sorted((int(r["start_us"]), int(r["end_us"])) for r in calls if r["phase"] == stage)
        for a, b in selected:
            assert start <= a <= b <= finish
            elapsed += max(0, b - max(cursor, a))
            cursor = max(cursor, b)
        print(stage, len(selected), "calls", elapsed, "us in CLI", finish - start, "us to join")


def restore(target, *versions):
    target.mkdir()
    for version in versions:
        for src in (ROOT / version).glob("*.py.src"):
            shutil.copyfile(src, target / src.stem)


def suite(target, count):
    run = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-q"],
        cwd=target, capture_output=True, text=True, timeout=20,
    )
    assert run.returncode == 0 and f"Ran {count} tests" in run.stderr, run.stderr


def example(target, ticket, passes):
    name = f"test_reserved_{ticket}.py"
    path = target / name
    shutil.copyfile(ROOT / "examples" / (name + ".src"), path)
    run = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", name, "-q"],
        cwd=target, capture_output=True, text=True, timeout=20,
    )
    path.unlink()
    assert "Ran 1 test " in run.stderr and run.returncode == (0 if passes else 1), run.stderr
    if not passes:
        expected = {"display": "KeyError: 'start'", "stubs": "unexpected keyword argument 'compact'",
                    "emit": "AssertionError:"}
        assert expected[ticket] in run.stderr, run.stderr


def observe(*args):
    value = subprocess.check_output([sys.executable, "-IB", ROOT / "check.py", *args],
                                    text=True, timeout=30)
    print(value.strip())
    return json.loads(value)


def run(folder):
    board, display, emit, booth, stubs = [folder / name for name in ("board", "display", "emit", "booth", "stubs")]
    restore(board, "old-board")
    restore(display, "old-board", "display")
    restore(emit, "old-board", "display", "emit")
    restore(booth, "old-booth")
    restore(stubs, "old-booth", "stubs")
    for path, count in ((board, 5), (display, 7), (emit, 7), (booth, 3), (stubs, 5)):
        suite(path, count)
    for ticket, before, after in (("display", board, display), ("stubs", booth, stubs), ("emit", display, emit)):
        example(before, ticket, False)
        example(after, ticket, True)
    example(emit, "display", True)
    # Change just the writer under the earlier suite.
    probe = folder / "probe"
    restore(probe, "old-board", "display")
    shutil.copyfile(emit / "schedule.py", probe / "schedule.py")
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-q"],
        cwd=probe, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 1 and "FAILED (failures=1)" in result.stderr, result.stderr
    assert "FAIL: test_mixed_schedule_survives_read_and_append" in result.stderr
    assert "'minute': 545" in result.stderr and "'start': '09:05'" in result.stderr
    handoff = json.loads((ROOT / "handoff.json").read_text(encoding="utf-8"))
    assert handoff["overturned"] == ["an earlier test no longer holds (test_board.py)"]
    assert observe("--booth", stubs) == {"booth": "passed"}
    assert observe(board, display) == {"passed": ["old", "display"], "rows": 8, "mixed": True}
    result = observe(board, display, emit)
    assert result["passed"] == ["old", "display", "emit", "display", "emit"]
    assert result["rows"] == 20
    assert result["old_reader"] == {"exception": "KeyError", "message": "'start'"}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to check assertions.")
    record()
    with TemporaryDirectory() as tmp:
        run(Path(tmp))

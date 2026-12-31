"""Run with python3 -IB replay.py. No checkout state or host commands required."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def require(condition, *detail):
    if not condition:
        raise ValueError(detail)


def records(filename):
    with (ROOT / filename).open(encoding="utf-8") as source:
        return list(csv.DictReader(source))


def run_suite(directory, pattern="test*.py", error=None):
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", pattern, "-q"],
        cwd=directory, text=True, capture_output=True, timeout=20,
    )
    trace = result.stderr
    require("Ran " in trace and "Ran 0 " not in trace and "ERROR" not in trace, trace)
    require(result.returncode == int(error is not None), trace)
    if error:
        require("AssertionError" in trace and error in trace, trace)


def install(folder, group, name, target=None):
    shutil.copyfile(ROOT / group / (name + ".py.src"), folder / ((target or name) + ".py"))


def check_delivery(row):
    worker, job = row["worker"], row["task"]
    other = "larch" if worker == "birch" else "birch"
    policy = {"birch": "current", "larch": "old"}[worker] if job == "board" else "starter"
    require(row["policy"] == policy and row["suite"] == "0", row)
    require(all(row[k] == "1" for k in ("pass_bound", "unsealed", "released", "clean_product")), row)
    require((row["original"] == row["final"]) == (row["commits"] == "0"), row)
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        expected = {"board_" + policy: 9037, "select_" + policy: 9037, "stamp_default": 1440}
        if job == "board":
            install(directory, worker, "manifest")
            install(directory, worker, "test_eligibility")
            install(directory, "common", "slips")
            install(directory, "common", "test_shop")
            expected["board_" + policy + "_discriminating"] = 5849
        else:
            install(directory, "common", "clock_manifest", "manifest")
            install(directory, "common", "clock_slips", "slips")
            install(directory, worker, "clock_test_shop", "test_shop")
            expected.update(stamp_false=1440, stamp_true=1440)
        run_suite(directory)
        scores = json.loads(subprocess.check_output(
            [sys.executable, "-IB", ROOT / "check.py", directory], timeout=20,
        ))
        for key, total in expected.items():
            require(scores[key] == dict(correct=total, total=total, errors=0), worker, key, scores[key])
        if job == "board":
            opposite = "old" if policy == "current" else "current"
            require(scores[f"board_{opposite}_discriminating"] ==
                    dict(correct=0, errors=0, total=5849), worker, opposite)
            install(directory, "common", "accept-board", "test_reserved_board")
            run_suite(directory, "test_reserved_board.py")
            install(directory, other, "manifest")
            run_suite(directory, "test_reserved_board.py")
            require(row["opposite_suite"] == "1", row)
            run_suite(directory, "test_eligibility.py", "FAIL: test_ticket_types_in_queue_order")
            install(directory, "common", "clock_manifest", "manifest")
            run_suite(directory, "test_reserved_board.py", "'C4 | 08a' != '08a | B7'")
        print(worker, job, policy, expected)


def trace():
    calls = records("calls.csv")
    for view in records("observations.csv"):
        worker = view["worker"]
        group = [c for c in calls if c["worker"] == worker]
        reads = [c["action"] for c in group if c["task"] == "board"]
        require("intent show" in reads and "next" in reads, worker)
        require(reads.count("assignment") == int(view["assignment_calls"]), view)
        times = sorted((int(c["start_us"]), int(c["end_us"])) for c in group)
        elapsed = last = 0
        for start, end in times:
            require(0 <= start <= end, start, end)
            elapsed += max(0, end - max(start, last))
            last = max(last, end)
        passes = [(int(c["end_us"]), c["task"]) for c in group if c["verdict"] == "pass"]
        when, job = min(passes)
        print(f"{worker}  {len(group)} calls  {elapsed / 1e6:.3f}s occupied  "
              f"first new pass {job} at {when / 1e6:.3f}s")


if __name__ == "__main__":
    deliveries = records("deliveries.csv")
    require(len(deliveries) == 4 and {(r["worker"], r["task"]) for r in deliveries} ==
            {(w, j) for w in ("larch", "birch") for j in ("board", "clock")}, deliveries)
    for delivery in deliveries:
        check_delivery(delivery)
    trace()

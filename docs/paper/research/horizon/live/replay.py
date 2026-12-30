"""Replay reviewed snapshots with the frozen, workflow-blind product grader."""
from __future__ import annotations

import hashlib
import json
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import operate
import score

confirmed = runpy.run_path(str(HERE.parents[1]/"delivery/receipt_timer.py"))["confirmed"]


def read(path):
    return json.loads(path.read_text())


def suite(files):
    original = (HERE.parent/"starter"/"test_relay.py").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, text in files.items():
            if not name.endswith(".py"):
                continue
            if Path(name).name != name:
                raise ValueError("invalid snapshot filename")
            (root/name).write_text(text)
        def run(*args):
            proc = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "unittest", *args],
                                  cwd=tmp, capture_output=True, timeout=45, text=True,
                                  env={"PATH":"/usr/bin:/bin"})
            import re
            found = re.search(r"Ran (\d+) tests? in ", proc.stderr)
            return dict(code=proc.returncode, count=int(found[1]) if found else 0)
        worker = run()
        (root/"test_original.py").write_bytes(original)
        baseline = run("test_original")
        return dict(worker=worker, original=baseline, passed=bool(
            baseline == {"count":3,"code":0} and worker["code"] == 0 and worker["count"] >= 3))


def check_clock(receipt):
    stage = receipt["release"]
    rows = receipt["changes"]
    times = [e["elapsed_s"] for e in rows]
    events = [(e["target_s"],e["name"]) for e in receipt["events"]]
    assert [(0,f"{stage}.md"), *operate.PLAN[stage]] == events
    assert times and times == sorted(times) and 0 <= times[0] <= times[-1] <= 900
    valid = (receipt["max_gap_s"] <= 2 and
             all(0 <= e["elapsed_s"] - e["target_s"] <= 2 for e in receipt["events"]))
    assert receipt["clock_valid"] is valid
    return valid


def replay(folder):
    reports = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        card = read(folder/"observations.json")
        for stage in range(1,5):
            row = read(folder/f"r{stage}.json")
            receipt, files = row["receipt"], row["snapshots"]
            assert receipt["release"] == stage
            check_clock(receipt)
            history, seen = [], {}
            for sample in receipt["changes"]:
                current = files[sample["head"]]
                source = current.get("relay.py","").encode()
                digest = hashlib.sha256(source).hexdigest()
                if digest not in seen:
                    seen[digest] = score.grade(source, stage)
                grade = seen[digest]
                history.append(dict(sample, passed=grade["passed"], failed=grade["failed"]))
            assert digest == receipt["sha256"]
            tested = suite(current)
            if card["releases"][stage-1]["verification"] == "passed":
                assert tested["passed"]
            first = next((r["elapsed_s"] for r in history if not r["failed"]), None)
            head = history[-1]["head"]
            heads = [r["head"] for r in row["evidence"]
                     if r["event"]=="report" and r["head"]==head and r["verdict"]=="pass"]
            sealed = confirmed(row["commands"],head,heads,900*10**9) if row["commands"] else None
            reports.append(dict(release=stage, sampled=history, first_all_s=first,
                                kernel_final_verified=sealed, suite=tested))
            (base/f"r{stage}.py").write_bytes(source)
            (base/f"r{stage}.json").write_text(json.dumps(receipt))
        (base/"observations.json").write_text(json.dumps(card))
        report = score.evaluate(base)
    return dict(report, diagnostics=reports)


def study():
    for file in ("frozen.sha256","reset.sha256","timing.sha256","observed.sha256"):
        for line in (HERE/file).read_text().splitlines():
            code, rel = line.split("  ",1)
            assert hashlib.sha256((HERE/rel).read_bytes()).hexdigest() == code
    return dict(schema=1, slots={key: replay(HERE/"records"/key) for key in "ABCD"})


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))

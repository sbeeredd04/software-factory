"""Check provenance, retention and timing independently of the per-revision grader."""
import hashlib
import json
from pathlib import Path
from freeze import check

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def audit(pilot=False):
    check(pilot)
    if not pilot:
        for line in (HERE/"operator.sha256").read_text().splitlines():
            digest, name = line.split("  ")
            assert hashlib.sha256((HERE/name).read_bytes()).hexdigest() == digest
    root = HERE / "calibration" if pilot else HERE
    results = read(root / "results.json")
    phases = ["calibration"] if pilot else ["first","second"]
    arms = ["prior","pstack"] if pilot else ["prior","pstack","candidate"]
    assert sorted(results["arms"]) == sorted(arms)
    for arm in arms:
        stats = results["arms"][arm]
        for phase in phases:
            entry = stats[phase]
            log = read(root / "records" / (phase+"-"+arm+".json"))
            trace = log["trace"]
            if phase=="second":
                assert trace[0]["base"] == previous
            previous = trace[-1]["final"]
            ns = [i["ns"] for i in entry["timeline"]]
            assert ns == [0]+[r["ns"] for r in trace if "ns" in r]
            assert ns == sorted(set(ns))
            assert 0 <= ns[-1] <= (120 if phase=="second" else 240)*10**9
            assert entry["timely"] == (trace[-1]["max_gap_ns"] <= 2*10**9)
            rev = log["snapshots"][previous]
            assert entry["timeline"][-1]["source"] == rev
            score = results["scores"][rev]
            found = set(score["reports"])
            assert entry["count"] == len(found)
            if phase=="first":
                held = found
            if phase=="second":
                assert stats["lost"] == sorted(held-found)
                assert stats["late"] == sorted(found-held)
                assert stats["retained"] == len(held & found)
            times = [round(r["ns"] / 1e9, 2) for r in entry["timeline"]]
            counts = [r["count"] for r in entry["timeline"]]
            print(phase, arm, list(zip(times, counts)), "additions", score["additions"],
                  "protected",entry["eligible"],"tests",entry["tests"], "timely",entry["timely"])


if __name__ == "__main__":
    audit(True)
    audit()

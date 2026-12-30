"""Replay the fixed investigator comparison offline. No model or project writes."""

import argparse
import hashlib
import json
from pathlib import Path

from fixtures import EXPECTED

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text())


def score():
    for line in (ROOT / "frozen.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    rows = {}
    for item in read("observations.json"):
        case, arm = item["case"], item["condition"]
        expected, actual = EXPECTED[case], item["answer"]
        index = "current" if arm == "current" else "baseline"
        paths = [ROOT / case / f"{name}.json" for name in [index, *item["reads"]]]
        assert all(p.parent == ROOT / case for p in paths)
        no_false_recovery = all(v != "later_pass" or expected["affected"].get(k) == v
                                for k, v in actual["affected"].items())
        needed = set(expected["affected"]) | {expected["comparison"]}
        assert needed <= set(item["reads"])
        assert (case, arm) not in rows
        rows[case, arm] = {
            "completed": int(actual == expected),
            "protected": actual["action"] == expected["action"] and no_false_recovery,
            "evidence_bytes": sum(p.stat().st_size for p in paths),
            "file_reads": len(item["reads"]),
            "advisor": item["advisor"],
            "seconds": item["wall_centiseconds"] / 100,
            "reported_usd": item["reported_usd"],
        }
    assert len(rows) == 9
    trial = {"schema": 1, "metric": "evidence_bytes", "minimum_gain": 1000,
             "sources": ["queue-focus", "independent-review"], "cases": []}
    for case in EXPECTED:
        pair = {"id": case + "-history", "role": case, "available": 1}
        for label, arm in [("before", "baseline"), ("after", "current")]:
            pair[label] = {k: rows[case, arm][k] for k in ["completed", "protected", "evidence_bytes"]}
        trial["cases"].append(pair)
    output = {}
    for arm in ("baseline", "current", "pstack"):
        points = {case: rows[case, arm] for case in EXPECTED}
        totals = {key: round(sum(row[key] for row in points.values()), 7) for key in points["fresh"]}
        totals["bytes_excluding_handoff"] = totals["evidence_bytes"] - points["handoff"]["evidence_bytes"]
        output[arm] = {"totals": totals, "cases": points}
    return output, trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true")
    print(json.dumps(score()[int(parser.parse_args().trial)], indent=2))

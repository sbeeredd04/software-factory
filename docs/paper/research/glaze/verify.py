"""Validate both sets of local records and independent analyses. No workers are started."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(folder, script):
    return subprocess.check_output([sys.executable, "-B", script], cwd=folder, text=True)


def check(valid, source):
    if not valid:
        raise ValueError(source)


def verify(folder, review):
    load = lambda f: json.loads((folder / f).read_text())
    print(run(folder, "replay.py").rstrip())
    audit = json.loads(run(folder, review))
    check(audit == load("independent.json"), review)
    results = load("results.json")
    rows = audit.get("trials", audit.get("rows"))
    check({r["worker"] for r in rows} == set(results), "membership")
    for row in rows:
        uid = row["worker"]
        r = results[uid]
        if "world" in row:
            check(r["before"] == row["pre"], uid)
            check(r["first_restored"] == row["first_strict"], uid)
            check(r["strict_ns"] / 1e9 == row["strict_s"], uid)
            check(r["delivered"] == (row["exact"] and row["timely"]), uid)
        else:
            check(r["first"] == (row["times_ns"].get("split") is not None), uid)
            check(r["identified_ns"] == row["times_ns"].get("unique"), uid)
            check(r["strict_ns"] == row["times_ns"]["priority"], uid)
            check(r["delivered"] == (row["accepted_public"] and row["limits"]), uid)
        check(r["case"] == [row.get("world",row.get("site")),row["age"],row["label"]], uid)
    print("Independent public checks agree for",len(results),"recorded profiles")


if __name__ == "__main__":
    verify(HERE, "review.py")
    verify(HERE / "cove", "audit.py")
    check(run(HERE, "alternatives.py") == (HERE / "alternatives.txt").read_text(), "setting space")
    print("Both saved comparisons and finite setting counts agree.")

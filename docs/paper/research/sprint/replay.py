"""Recount the six paired blocks without importing or executing the benchmark."""

import json
import math
from itertools import permutations
from pathlib import Path
from statistics import median

ARMS = ("before", "after", "mixed")
ENDPOINTS = ("inventory", "installation", "delivery", "total")
COMMANDS = ("setup", "config", "feature show", "feature parallel", "next", "begin",
            "verify", "seal", "improve")


def recount(rows):
    expected = [(i, arm) for i, order in enumerate(permutations(ARMS)) for arm in order]
    if [(r["block"], r["arm"]) for r in rows] != expected:
        raise ValueError("Expected all six permutations in recorded order")

    reference = rows[0]["evidence"]
    required = {"feature listing", "change-test", "test"}
    if reference["phase"] != "done" or not required <= {
        key for key, result in reference["checks"] if result == "pass"
    }:
        raise ValueError("Missing completed delivery or passing checks")
    if not all(reference[key] for key in ("map", "read", "group")):
        raise ValueError("Missing evidence digest")

    blocks = [{} for _ in range(6)]
    for row in rows:
        if row["evidence"] != reference:
            raise ValueError("Evidence differs across runs")
        if not math.isclose(row["installation"] + row["delivery"], row["total"]):
            raise ValueError("Inconsistent total")
        times = {k: row[k] for k in ENDPOINTS}
        times.update({k: row["commands"][k] for k in COMMANDS})
        if not all(math.isfinite(t) and t > 0 for t in times.values()):
            raise ValueError("Invalid elapsed time")
        blocks[row["block"]][row["arm"]] = times

    print("18 runs, 6 blocks, matching recorded evidence")
    print("endpoint (ms)       before     after     mixed    B/A    B/M    A/M")
    for key in ENDPOINTS + COMMANDS:
        before, after, mixed = ([b[arm][key] for b in blocks] for arm in ARMS)
        times = " ".join(f"{median(values):9.2f}" for values in (before, after, mixed))
        pairs = ((before, after), (before, mixed), (after, mixed))
        ratios = [median(x / y for x, y in zip(a, b, strict=True)) for a, b in pairs]
        print(f"{key:16} {times}", *(f"{ratio:6.2f}" for ratio in ratios))

    savings = [1 - b["mixed"]["delivery"] / b["after"]["delivery"] for b in blocks]
    print(f"Median delivery time saved by mixed vs after = {median(savings):.2%}")


if __name__ == "__main__":
    with Path(__file__).with_name("runs.jsonl").open(encoding="utf-8") as stream:
        recount([json.loads(line) for line in stream])


def read_mix():
    from pathlib import Path

    rows = [json.loads(line) for line in Path(__file__).with_name("heldout.jsonl").read_text().splitlines()]
    assert len(rows) == 18 and len({tuple(r["outputs"]) for r in rows}) == 1
    assert len(rows[0]["outputs"]) == 6
    groups = []
    for b in range(6):
        group = {r["arm"]: r["ms"] for r in rows if r["block"] == b}
        assert set(group) == {"old", "new", "mixed"}
        assert all(0 < ms < float("inf") for ms in group.values())
        groups.append(group)
    print("Read mix (ms)", [round(median(v[a] for v in groups), 2) for a in ("old", "new", "mixed")])
    print("Read mix median saving (%)", round(median(100*(1-g["mixed"]/g["new"]) for g in groups), 2))


if __name__ == "__main__":
    read_mix()

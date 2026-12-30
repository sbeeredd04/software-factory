"""Challenge the exploratory policy with more expensive and missing lookups."""
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

audit = run_path(str(Path(__file__).with_name("audit.py")))
simulate = audit["simulate"]
simulate.__globals__["decide"] = audit["split"]


def unavailable(case, baseline):
    # A failed lookup has no feedback, so reserve its price from the initial
    # budget only when the original display and export repairs leave room.
    # In this grid every goal run repairs ABCD. Repairs cost at most 11
    # including the first wrong attempt, before the final check is reserved.
    prefix = []

    def watch(policy, view):
        action = audit["split"](policy, view)
        prefix.append(action[0])
        return action

    with patch.dict(simulate.__globals__, decide=watch):
        assert simulate(case, "goal", (13, 2, True)) == baseline
    if "screen" not in prefix:
        return baseline
    repairs = prefix[:prefix.index("screen")]
    assert all(a in ("A", "B", "C", "D", "S") for a in repairs)
    if sum(3 if a == "S" else 2 for a in repairs) + 2 + 1 > 13:
        return baseline
    row = simulate(case, "goal", (11, 2, True))
    assert all(row[x] for x in "ABCD")
    row["spent"] += 2
    assert row["spent"] <= 13
    return row


print("size range N price goal gate gain loss goal_calls gate_calls goal_spent gate_spent")
for n, cases in audit["CASES"].items():
    for label, group in (("all", cases), ("covered", [c for c in cases if (c[3] or 0) <= 2])):
        for price in (1, 2, 3, 4, "miss"):
            setting = (13, 2 if price == "miss" else price, True)
            base = [simulate(c, "goal", setting) for c in group]
            runs = [unavailable(c, b) if price == "miss" else simulate(c, "gate", setting)
                    for c, b in zip(group, base, strict=True)]
            diff = [r["ok"] - b["ok"] for r, b in zip(runs, base, strict=True)]
            print(n, label, len(group), price, sum(r["ok"] for r in base),
                  sum(r["ok"] for r in runs), diff.count(1), diff.count(-1),
                  *(sum(r[k] for r in rows) for k in ("calls", "spent") for rows in (base, runs)))

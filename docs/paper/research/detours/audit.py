"""Post-score audit and component comparison against the frozen simulator."""
from itertools import product
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
model = run_path(str(ROOT / "replay.py"))
simulate = model["simulate"]
original = model["decide"]
CASES = {n: list(product([n], ("shared", "separate", "mixed"),
                         ("feed", "local", "absent"), [None, *range(1, n + 1)]))
         for n in (4, 8)}


def audit():
    assert __debug__, "Run without -O"
    # Staged shared edits must surface a protected failure on healthy feeds.
    assert model["Site"]("", "ABC", None).check({"S"}) == "ABCDP"
    rows = (ROOT / "results.txt").read_text().strip().split("\n\n")
    runs = first = 0
    for block in rows:
        head, labels, *records = block.splitlines()
        args = head.split()
        if args[9] != "all":
            continue
        n, budget, price = (int(args[i]) for i in (1, 3, 6))
        setting = (budget, price, args[8] == "True")
        cases = CASES[n]
        assert int(args[-1]) == len(cases)
        table = {}
        for line in records:
            policy, *values = line.split()
            saved = dict(zip(labels.split()[1:], map(int, values), strict=True))
            observed = {}
            results = []
            for case in cases:
                calls = []

                def capture(name, view):
                    action = original(name, view)
                    calls.append((view, action))
                    return action

                with patch.dict(simulate.__globals__, decide=capture):
                    r = simulate(case, policy, setting)
                view, action = calls[0]
                assert observed.setdefault(view, action) == action
                assert r["spent"] <= budget
                assert r["lostP"] == 0
                assert r["ok"] == all(r[x] for x in "ABCDG")
                assert r["rejectP"] <= int(case[1] == "separate")
                minimum = {"shared": 3, "separate": 6, "mixed": 5}[case[1]]
                if r["ok"]:
                    assert r["spent"] >= (minimum + 2 + 1 + int(bool(case[3])) +
                                          sum(r[x] for x in ("side", "wrong", "traces", "calls")))
                results.append(r)
                runs += 1
            assert len(observed) == 6  # three hints and G red/green, no cause/position
            first += len(observed)
            table[policy] = results
            for field in results[0]:
                assert sum(r[field] for r in results) == saved[field]
            pairs = [x["ok"] - b["ok"] for x, b in zip(results, table["goal"], strict=True)]
            assert all(pairs.count(v) == saved[k] for v, k in
                       [(1, "gain"), (0, "tie"), (-1, "loss")])
        assert len(table) == 4
    assert runs == 3024
    print("Audit passed.", runs, "finite simulations,", first, "initial observation groups.")


def split(policy, view):
    if policy == "display":
        policy = "trace" if any(x in view.red for x in "ABC") else "goal"
    if policy == "gate":
        policy = "goal" if any(x in view.red for x in "ABCD") else "trace"
    return original(policy, view)


def compare():
    with patch.dict(simulate.__globals__, decide=split):
        for n in CASES:
            for label, cases in (("all", CASES[n]),
                                 ("covered", [c for c in CASES[n] if (c[3] or 0) <= 2])):
                print(n, label, "N", len(cases))
                print("policy ok gain loss tie side wrong traces calls spent")
                for p in ("goal", "display", "gate", "trace"):
                    runs = [simulate(c, p, (13, 2, True)) for c in cases]
                    if p == "goal":
                        base = runs
                    delta = [r["ok"] - b["ok"] for r, b in zip(runs, base, strict=True)]
                    print(p, sum(r["ok"] for r in runs), *(delta.count(d) for d in (1, -1, 0)),
                          *(sum(r[k] for r in runs) for k in ("side", "wrong", "traces", "calls", "spent")))


if __name__ == "__main__":
    audit()
    compare()

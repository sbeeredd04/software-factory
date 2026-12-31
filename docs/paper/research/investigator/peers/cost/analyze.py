"""Summarize paired observations. Real runtimes vary from run to run."""
import json
from statistics import median
import sys

from benchmark import ARMS, CASES, ORDER


def expected(case, n, arm):
    if case == "easy":
        return "b-0000", "p-0000"
    if case == "both":
        return ("b-0000" if arm == "first" else "b-0001"), "p-0000"
    if case == "hidden" and arm != "baseline":
        return f"b-{n-1:04}", "p-0000"
    if case == "recovered" and arm != "baseline":
        return "b-0002", "p-0000"
    return "b-0000", None


def analyze(data):
    results, misses = {}, []
    for arm, observed in data["outcomes"].items():
        for case, n in CASES:
            name = f"{case}-{n}"
            peer, match = expected(case, n, arm)
            row = observed[name]
            if (row["pair"], row["pass"]) != (["a", peer], match):
                misses.append(f"{arm} {name} pair")
            if expected(case, n, "baseline") == (peer, match):
                if row != data["outcomes"]["baseline"][name]:
                    misses.append(f"{arm} {name} changed output")
        if not data["samples"]:
            continue
        order = [(ARMS[int(i)], 41 + b) for b, seq in enumerate(ORDER) for i in seq]
        assert [(s["arm"], s["seed"]) for s in data["samples"]] == order
        series = {a: [s["cost_ns"] for s in data["samples"] if s["arm"] == a] for a in ARMS}
        stats = {}
        for name in observed:
            stats[name] = {}
            for k, clock in enumerate(("cpu", "wall")):
                values = [s[name][k] for s in series[arm]]
                reference = [s[name][k] for s in series["baseline"]]
                stats[name][clock] = {
                    "median_ms": median(values) / 1e6,
                    "median_delta_ms": median(x-y for x, y in zip(values, reference)) / 1e6,
                    "median_ratio": median(x/y for x, y in zip(values, reference)),
                }
        growth = median(s["miss-2048"][0] / s["miss-512"][0] for s in series[arm])
        results[arm] = {"cases": stats, "cpu_growth": growth, "quadratic_warning": growth >= 9}
    return {"schema": 1, "results": results, "unexpected": misses}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        summary = analyze(json.load(f))
    print(json.dumps(summary, indent=2, sort_keys=True))
    sys.exit(bool(summary["unexpected"]))

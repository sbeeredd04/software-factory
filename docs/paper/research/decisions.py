"""Descriptive information and break-even cost calculations. No trial runner."""
import argparse
import json
from math import log2
from pathlib import Path

HERE = Path(__file__).resolve().parent


def extract(folder):
    def rows(series, path, n):
        data = json.loads((folder / path / (series + "-rows.json")).read_text())
        if len(data) != n:
            raise ValueError("Unexpected experiment length")
        return data

    trial = rows("h51", "read-back", 72)
    if len({x["run"] for x in trial}) != 72 or any(type(x["pass_before"]) is not bool for x in trial):
        raise ValueError("Missing or duplicated H51 result")
    cells = [[sum((not r["pass_before"]) == y and bool(r["strikes"]) == z for r in trial)
              for z in (0, 1)] for y in (0, 1)]
    data = rows("h58", "openings", 96)
    results = {}
    for arm in ("sstack", "pstack"):
        a = [r for r in data if r["arm"] == arm]
        if len(a) != 24 or len({r["task"] for r in a}) != 24 or any(r["words_plan"] for r in a):
            raise ValueError("Require distinct tasks with no plans")
        if any(type(r[k]) is not bool for k in ("r1", "r2", "reworked") for r in a):
            raise ValueError("Missing H58 verdict")
        results[arm] = dict(before_words=sum(sum(r["words_before"]) for r in a),
                            closing_words=sum(r["words_closing"] for r in a),
                            opening_messages=sum(len(r["words_before"]) for r in a),
                            rework=sum(r["reworked"] for r in a),
                            first_misses=sum(not r["r1"] for r in a),
                            final_misses=sum(not r["r2"] for r in a))
    return {"schema": 1, "H51_error_by_strike": cells, "H58": results}


def entropy(freq):
    n = sum(freq)
    return -sum(x / n * log2(x / n) for x in freq if x)


def frontier(arms):
    """Ideal fluid ceiling per service period, based on H58 aggregate demands.
    One service unit per build or revision. No price for a wait or context switch.
    """
    need = {arm: (24 + a["rework"], a["before_words"] + a["closing_words"], 24 - a["final_misses"])
            for arm, a in arms.items()}
    s, p = need["sstack"], need["pstack"]
    cross = s[1] * p[2] / (s[2] * p[0])
    if not (p[1] / p[0] < cross < s[1] / s[0]):
        raise ValueError("Different limiting regimes at crossover")
    return dict(crossing_words_per_worker_unit=cross,
                relative_at_low_reading_capacity=(s[2] / s[1]) / (p[2] / p[1]),
                relative_at_high_reading_capacity=(s[2] / s[0]) / (p[2] / p[0]),
                ceilings_per_100_worker_units={
                    str(r): {a: round(100 * ok * min(1 / cost, r / words), 3)
                             for a, (cost, words, ok) in need.items()}
                    for r in [100, 250, 300, 400, 500, 700, 1000]})


def derive(data):
    cells = data["H51_error_by_strike"]
    n = sum(map(sum, cells))
    before = entropy(list(map(sum, cells)))
    after = sum(sum(col) * entropy(col) / n for col in zip(*cells))
    arms = data["H58"]
    delta = {key: arms["sstack"][key] - arms["pstack"][key] for key in arms["sstack"]}
    words = delta["before_words"] + delta["closing_words"]
    return dict(schema=1, capacity=frontier(arms), starting_bits=before, residual_bits=after, information_bits=before-after,
                difference=delta, extra_words=words, words_per_rework_avoided=words / -delta["rework"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="verify aggregate against the saved experiments folder")
    parser.add_argument("--extract", type=Path, help="print aggregate from saved rows")
    args = parser.parse_args()
    if args.extract:
        result = extract(args.extract)
    else:
        saved = json.loads((HERE / "decisions.json").read_text())
        if args.check and saved != extract(args.check):
            raise ValueError("Saved counts differ from rows")
        result = derive(saved)
    print(json.dumps(result, indent=2, sort_keys=True))

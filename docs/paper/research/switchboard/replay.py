"""Recount measured blocks including matched commands and a modelled hybrid."""
import json, statistics, math
from pathlib import Path

def rank(values, q):
    return sorted(values)[math.ceil(q * len(values)) - 1]

def summarize(rows):
    cases = {}
    for r in rows:
        if r["mismatch"]:
            raise ValueError("command mismatch")
        if r["block"] < 0:
            continue
        runs = r["runs"]
        if len({(s["code"], s["err"], s["data"]) for s in runs.values()}) != 1:
            raise ValueError("output changed")
        d = cases.setdefault(r["case"], {})
        if r["block"] in d:
            raise ValueError("duplicate")
        d[r["block"]] = {k: v["ms"] for k, v in runs.items()}
    mix = ("status", "next", "large-one", "large-group", "improve")
    if len(cases) != 9 or any(set(v) != set(range(12)) for v in cases.values()):
        raise ValueError("missing data")
    cases["mix"] = {b: {k: sum(cases[c][b].get(k, cases[c][b]["lazy"]) for c in mix)
                         for k in ("release", "lazy", "rust")} for b in range(12)}
    results = {}
    for c, cells in cases.items():
        items = {}
        for key in ("release", "lazy", "rust"):
            if key not in cells[0]:
                continue
            t = [r[key] for r in cells.values()]
            items[key] = {"median": round(statistics.median(t), 2), "p90": round(rank(t, .9), 2)}
            if key == "release":
                continue
            base = min(("release", "lazy"), key=lambda k: items[k]["median"]) if key == "rust" else "release"
            saves = [r[base] - r[key] for r in cells.values()]
            items[key].update(base=base, faster=sum(v > 0 for v in saves),
                              saving=round(statistics.median(saves), 2),
                              percent=round(100 * statistics.median((r[base] - r[key])/r[base] for r in cells.values()), 2))
        results[c] = items
    return results

if __name__ == "__main__":
    rows = list(map(json.loads, Path(__file__).with_name("timings.jsonl").read_text().splitlines()))
    print(json.dumps(summarize(rows), indent=2))


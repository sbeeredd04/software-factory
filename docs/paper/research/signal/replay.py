"""Recount the saved decisions and times. Does not start the local trials."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path

from costs import summary
from score import score

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, what):
    if not ok:
        raise ValueError(what)


def minimum(rows):
    groups = defaultdict(Counter)
    for row in rows:
        require(type(row["useful"]) is bool, "Unscored row in the finite calculation")
        groups[row["actual"], row["reason"]][row["useful"]] += 1
    conflicts = [{"request": k[0], "reason": k[1], "continue": v[True], "stop": v[False]}
                 for k, v in sorted(groups.items()) if v[True] and v[False]]
    floor = sum(min(v[True], v[False]) for v in groups.values())
    require(0 < len(groups) <= 10, "Unexpected number of signatures")
    best = min(sum(bucket[not vote] for bucket, vote in zip(groups.values(), rule))
               for rule in product((True, False), repeat=len(groups)))
    require(floor == best, "Formula and enumeration differ")
    return {"errors": floor, "rules": 2 ** len(groups), "conflicts": conflicts}


def outcome(rows):
    ids = [r["id"] for r in rows]
    verdict = score(*[[r[k] for r in rows] for k in ("actual", "proposed", "useful")])
    return verdict, {"counts": verdict["totals"], "fixes": [ids[i] for i in verdict["fixes"]],
                     "losses": [ids[i] for i in verdict["regressions"]],
                     "always_continue": sum(r["useful"] for r in rows),
                     "finite": minimum(rows)}


def recount(root=ROOT):
    data = read(root / "observations.json")
    checks = read(root / "review.json")
    result, combined = {}, []
    for name in ("first", "external"):
        labels = read(root / (name + "-labels.json"))["labels"]
        run = data[name]["report"]
        rows = run["rows"]
        ids = [r["id"] for r in rows]
        require(len(set(ids)) == len(ids) and ids == [r["id"] for r in labels], name + " order")
        require(checks[name] == [r["useful"] for r in labels] == [r["useful"] for r in rows],
                name + " owner labels")
        for row in rows:
            signs = {"no_delta": False, "content": True, "receipt": True, "finding": True, "unknown": None}
            require(signs[row["reason"]] is row["proposed"], name + " reason")
        verdict, result[name] = outcome(rows)
        require(verdict == run["score"], name + " report")
        combined.extend(rows)
    result["combined"] = outcome(combined)[1]
    for name in ("small", "large"):
        pairs = data[name]["pairs"]
        require(len(pairs) == 30, name + " count")
        for i, row in enumerate(pairs, start=1):
            require(row["first"] == ("control" if i % 2 else "combined") and row["pair"] == i,
                    name + " order")
            require(row["combined"] is row["control"] is False, name + " unstable hook")
            require(row["added_ns"] == row["combined_ns"] - row["control_ns"], name + " pairing")
        result[name] = summary(pairs)
        require(result[name] == data[name]["summary"], name + " timing")
    return result


if __name__ == "__main__":
    print(json.dumps(recount(), indent=2, sort_keys=True))

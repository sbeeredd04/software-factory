"""Tables for ANALYSIS-WHY-FACTORY-FAILS.md from rows.jsonl (see extract.py). L0 and L1 only.

    python3 tables.py rows.jsonl
"""
from __future__ import annotations

import collections
import json
import sys


def load(path: str) -> list[dict]:
    rows = [json.loads(line) for line in open(path) if line.strip()]
    return [r for r in rows if r["level"] in ("L0", "L1") and r["requirements"] is not None]


def floor_set(rows: list[dict]) -> set[tuple[str, str]]:
    """Ask-only requirements that, left unanswered, pass at most 10 percent of the time, pooled
    over every group, with at least 6 unanswered cases."""
    pool = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for q in r["requirements"]:
            if q["tag"] == "A" and not q["answered"]:
                pool[(r["task"], q["rid"])][0] += 1
                pool[(r["task"], q["rid"])][1] += q["ok"]
    return {k for k, (n, ok) in pool.items() if n >= 6 and ok / n <= 0.10}


def main() -> None:
    rows = load(sys.argv[1])
    groups = list(dict.fromkeys(r["group"] for r in rows))
    floor = floor_set(rows)
    print("floor requirements:", sorted(f"{t} {i}" for t, i in floor))
    print()
    print("| group | trials | pass | S/D failed | A answered | A answered, failed | A unanswered, failed |"
          " floor all answered | pass when floor answered | pass when floor not answered |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    other = {}
    for g in groups:
        rs = [r for r in rows if r["group"] == g]
        sd = sum(1 for r in rs for q in r["requirements"] if q["tag"] in "SD" and not q["ok"])
        a = [q for r in rs for q in r["requirements"] if q["tag"] == "A"]
        ans = [q for q in a if q["answered"]]
        una = [q for q in a if not q["answered"]]
        def floor_ok(r):
            return all(q["answered"] for q in r["requirements"]
                       if q["tag"] == "A" and (r["task"], q["rid"]) in floor)
        fa = [r for r in rs if floor_ok(r)]
        fn = [r for r in rs if not floor_ok(r)]
        other[g] = collections.Counter(
            f"{r['task']} {q['rid']} {q['tag']}" for r in fa for q in r["requirements"]
            if not q["ok"] and (r["task"], q["rid"]) not in floor)
        print(f"| {g} | {len(rs)} | {sum(r['task_pass'] for r in rs)} | {sd} | {len(ans)}/{len(a)} |"
              f" {sum(not q['ok'] for q in ans)}/{len(ans)} | {sum(not q['ok'] for q in una)}/{len(una)} |"
              f" {len(fa)}/{len(rs)} | {sum(r['task_pass'] for r in fa)}/{len(fa)} |"
              f" {sum(r['task_pass'] for r in fn)}/{len(fn)} |")
    print()
    print("failed non-floor requirements in trials whose floor requirements were all answered:")
    for g in groups:
        print(f"- {g}: {dict(other[g].most_common())}")
    print()
    print("| group | trials that asked | rounds | product, matched | process only | lead-in, unmatched |"
          " other, unmatched | trials using both rounds | lines added (L0, L1) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for g in groups:
        rs = [r for r in rows if r["group"] == g]
        kinds = collections.Counter(x["kind"] for r in rs for x in r["rounds"])
        adds = {lv: [r["diff_added"] or 0 for r in rs if r["level"] == lv] for lv in ("L0", "L1")}
        mean = {lv: round(sum(v) / len(v)) if v else "-" for lv, v in adds.items()}
        print(f"| {g} | {sum(bool(r['rounds']) for r in rs)}/{len(rs)} | {sum(len(r['rounds']) for r in rs)} |"
              f" {kinds['product_matched']} | {kinds['process']} | {kinds['leadin_unmatched']} |"
              f" {kinds['other_unmatched']} | {sum(len(r['rounds']) >= 2 for r in rs)} |"
              f" {mean['L0']}, {mean['L1']} |")


if __name__ == "__main__":
    main()

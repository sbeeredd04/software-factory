"""Score H39 (HYPOTHESIS-H39.md) from bench result rows.

    python3 h39_score.py <results-dir> baseline=STAMP factory=STAMP pstack=STAMP pocock=STAMP
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extract import requirement_rows, round_kind  # noqa: E402


def fisher(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    def p(x: int) -> float:
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)
    obs = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, r1 + c1 - n), min(r1, c1) + 1) if p(x) <= obs + 1e-12))


# Bench defect found during the run: these hidden tests read README.md next to the test file,
# which the grader copies to /grader, so they fail in every arm at every level. The pre-registered
# score keeps them; --corrected counts a trial as passing when they are its only failures.
DEFECTIVE = {"test_readme_states_the_limit", "test_readme_states_the_current_rate"}
CORRECTED = False


def passed(r: dict) -> bool:
    if r.get("task_pass") or not CORRECTED:
        return bool(r.get("task_pass"))
    tail = r.get("hidden_tail") or ""
    failed = set(re.findall(r"FAILED \S*::(\w+)", tail))
    m = re.search(r"(\d+) failed", tail)
    return bool(failed) and failed <= DEFECTIVE and m is not None and int(m.group(1)) == len(failed)


def main() -> None:
    global CORRECTED
    argv = [a for a in sys.argv[1:] if a != "--corrected"]
    CORRECTED = len(argv) != len(sys.argv) - 1
    results = Path(argv[0])
    arms = dict(a.split("=") for a in argv[1:])
    print("score:", "corrected (README tests excluded)" if CORRECTED else "pre-registered")
    data = {}
    for arm, stamp in arms.items():
        rows = [json.loads(x) for x in (results / f"{stamp}.jsonl").read_text().splitlines() if x.strip()]
        data[arm] = [r for r in rows if r.get("arm") == arm and r.get("valid")]
    tasks = sorted({r["task"] for rs in data.values() for r in rs})
    vague = lambda r: r["level"] in ("L0", "L1")
    kept = []
    for t in tasks:
        ps = [passed(r) for rs in data.values() for r in rs if r["task"] == t and vague(r)]
        if ps and (all(ps) or not any(ps)):
            print(f"excluded by the rule: {t} ({'all pass' if all(ps) else 'all fail'})")
        else:
            kept.append(t)
    print()
    print("| arm | primary pass (kept tasks, L0+L1) | requirement pass (L0+L1) | L2 pass |"
          " ask-only answered | process rounds | stated/discoverable broken | per task (L0+L1) |")
    print("|---|---|---|---|---|---|---|---|")
    prim = {}
    for arm, rs in data.items():
        v = [r for r in rs if vague(r)]
        k = [r for r in v if r["task"] in kept]
        reqs = [q for r in v for q in (requirement_rows(r) or [])]
        a = [q for q in reqs if q["tag"] == "A"]
        rounds: list[str] = []
        for r in v:
            by: dict[int, list[dict]] = {}
            for q in r.get("questions") or []:
                by.setdefault(q["round"], []).append(q)
            rounds += [round_kind(qs) for qs in by.values()]
        l2 = [r for r in rs if r["level"] == "L2"]
        prim[arm] = (sum(passed(r) for r in k), len(k))
        per = {t: f"{sum(passed(r) for r in v if r['task'] == t)}/{sum(r['task'] == t for r in v)}"
               for t in tasks}
        print(f"| {arm} | {prim[arm][0]}/{prim[arm][1]} | {sum(q['ok'] for q in reqs)}/{len(reqs)} |"
              f" {sum(passed(r) for r in l2)}/{len(l2)} |"
              f" {sum(q['answered'] for q in a)}/{len(a)} | {rounds.count('process')}/{len(rounds)} |"
              f" {sum(1 for q in reqs if q['tag'] in 'SD' and not q['ok'])} | {per} |")
    if "factory" in prim:
        fa, fn = prim["factory"]
        print()
        for arm, (p, n) in prim.items():
            if arm != "factory":
                print(f"factory vs {arm}: {fa}/{fn} vs {p}/{n}, Fisher p = {fisher(fa, fn - fa, p, n - p):.3f}")


if __name__ == "__main__":
    main()

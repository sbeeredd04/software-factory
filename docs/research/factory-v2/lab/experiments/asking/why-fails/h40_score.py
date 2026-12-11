"""Score H40 (HYPOTHESIS-H40.md) from bench result rows of `bench/run.py --unattended` runs.

    python3 h40_score.py [--corrected] <results-dir> baseline=STAMP[,STAMP] factory=STAMP pstack=STAMP pocock=STAMP

The factory arm (B in the spec) is the key `factory`. Only valid unattended rows at L0 and L1 count.
Per requirement, a failure comes from the row's hidden_failed (every failing hidden test) when the
row has it, else from the 400-character pytest tail as extract.py reads it. A trial with an
unreadable tail, or with failing hidden tests but no failing test named (a collection error, a
timeout), is unscorable: counted and left out of the requirement measures, not counted as all ok. --corrected drops the
README tests the H39 run found defective (h39_score.DEFECTIVE), as h39_score.py --corrected does.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import h39_score as H39  # noqa: E402
from extract import task_info  # noqa: E402

B = "factory"
LEVELS = ("L0", "L1")
RECALL_BAR = 0.70


def failed_tests(row: dict) -> set[str] | None:
    """The failing hidden tests, or None when only an unreadable tail is there."""
    if isinstance(row.get("hidden_failed"), list):
        failed = set(row["hidden_failed"])
        if not failed and row.get("hidden_pass") is not True:
            return None  # e.g. the hidden tests failed to collect: no per-test outcome to read
    else:
        tail = row.get("hidden_tail") or ""
        failed = {m.group(1) for m in re.finditer(r"(?:FAILED|ERROR) \S*::(test_\w+)", tail)}
        count = sum(int(m.group(1)) for m in re.finditer(r"(\d+) (?:failed|error)", tail))
        if ("passed" not in tail and "failed" not in tail) or len(failed) != count:
            return None
    return failed - H39.DEFECTIVE if H39.CORRECTED else failed


def requirements(row: dict) -> list[dict] | None:
    """Per non-free requirement with hidden tests: id, tag at this level, ok, flagged."""
    info, failed = task_info(row["task"]), failed_tests(row)
    if not info or failed is None:
        return None
    rec, tests = info
    flagged = set(row.get("flagged_ids") or [])
    out = []
    for req in rec["requirement"]:
        tag = (req.get("tags") or {}).get(row.get("level") or "L0")
        mine = [t for t, ids in tests.items() if req["id"] in ids]
        if mine and tag != "F":
            out.append({"rid": req["id"], "tag": tag, "ok": not any(t in failed for t in mine),
                        "flagged": req["id"] in flagged})
    return out


def arm_scores(rows: list[dict]) -> dict:
    """Task pass, requirement pass, flag recall and silent errors per trial for one arm's rows."""
    scored = [(r, requirements(r)) for r in rows]
    reqs = [q for _, qs in scored if qs is not None for q in qs]
    trials = sum(qs is not None for _, qs in scored)
    failed_a = [q for q in reqs if q["tag"] == "A" and not q["ok"]]
    silent = sum(1 for q in reqs if not q["ok"] and not q["flagged"])
    return {
        "trials": len(rows), "task_pass": sum(H39.passed(r) for r in rows), "unscorable": len(rows) - trials,
        "req_pass": sum(q["ok"] for q in reqs), "req_total": len(reqs),
        "flag_hits": sum(q["flagged"] for q in failed_a), "failed_a": len(failed_a),
        "recall": sum(q["flagged"] for q in failed_a) / len(failed_a) if failed_a else None,
        "silent": silent, "silent_per_trial": silent / trials if trials else None,
        "listed": sum(bool(r.get("assumptions_found")) for r in rows),
        "items": sum(r.get("assumptions_count") or 0 for r in rows),
        "ended_on_question": sum(bool(r.get("asked_question")) for r in rows),
    }


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.0%}"


def num(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def predictions(scores: dict[str, dict]) -> list[str]:
    """P1-P3 readouts: B against each other arm. A missing value fails the comparison."""
    if B not in scores:
        return ["P1-P3: no factory arm given"]
    b, others = scores[B], {a: s for a, s in scores.items() if a != B}
    verdict = lambda ok: "holds" if ok else "fails"
    rate = lambda s: s["task_pass"] / s["trials"] if s["trials"] else None
    out, lost = [], []
    bar = b["recall"] is not None and b["recall"] >= RECALL_BAR
    for arm, s in others.items():
        p1 = rate(b) is not None and rate(s) is not None and rate(b) >= rate(s)
        p = H39.fisher(b["task_pass"], b["trials"] - b["task_pass"], s["task_pass"], s["trials"] - s["task_pass"])
        out.append(f"P1 vs {arm}: {b['task_pass']}/{b['trials']} vs {s['task_pass']}/{s['trials']},"
                   f" Fisher p = {p:.3f} -> {verdict(p1)}")
    out.append(f"P2 bar: factory flag recall {pct(b['recall'])} ({b['flag_hits']}/{b['failed_a']})"
               f" vs {RECALL_BAR:.0%} -> {verdict(bar)}")
    for arm, s in others.items():
        p2 = b["recall"] is not None and (s["recall"] is None or b["recall"] > s["recall"])
        out.append(f"P2 vs {arm}: {pct(b['recall'])} vs {pct(s['recall'])} -> {verdict(p2)}")
        bs, os_ = b["silent_per_trial"], s["silent_per_trial"]
        p3 = bs is not None and os_ is not None and bs < os_
        tie = " (tie)" if bs is not None and bs == os_ else ""
        out.append(f"P3 vs {arm}: {num(bs)} vs {num(os_)} silent errors per trial -> {verdict(p3)}{tie}")
        if not (bar and p2 and p3):
            lost.append(arm)
    out.append(f"Falsified for the factory: P2 or P3 fails against {', '.join(lost)}" if lost
               else "Not falsified: P2 and P3 hold against every arm")
    return out


def load(results: Path, arms: dict[str, str]) -> dict[str, list[dict]]:
    data = {}
    for arm, stamps in arms.items():
        rows = [json.loads(x) for s in stamps.split(",") for x in (results / f"{s}.jsonl").read_text().splitlines()
                if x.strip()]
        data[arm] = [r for r in rows if r.get("arm") == arm and r.get("valid") and r.get("unattended")
                     and r.get("level") in LEVELS]
    return data


def report(data: dict[str, list[dict]]) -> list[str]:
    scores = {arm: arm_scores(rs) for arm, rs in data.items()}
    lines = ["| arm | task pass (L0+L1) | requirement pass | flag recall (failed ask-only) |"
             " silent errors / trial | unscorable | lists found | items | ended on a question |",
             "|---|---|---|---|---|---|---|---|---|"]
    for arm, s in scores.items():
        lines.append(f"| {arm} | {s['task_pass']}/{s['trials']} | {s['req_pass']}/{s['req_total']} |"
                     f" {pct(s['recall'])} ({s['flag_hits']}/{s['failed_a']}) | {num(s['silent_per_trial'])} |"
                     f" {s['unscorable']} | {s['listed']}/{s['trials']} | {s['items']} |"
                     f" {s['ended_on_question']}/{s['trials']} |")
    return lines + [""] + predictions(scores)


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--corrected"]
    H39.CORRECTED = len(args) != len(argv)
    if len(args) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    print("score:", "corrected (README tests excluded)" if H39.CORRECTED else "pre-registered")
    data = load(Path(args[0]), dict(a.split("=", 1) for a in args[1:]))
    print("\n".join(report(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

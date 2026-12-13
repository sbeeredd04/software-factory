#!/usr/bin/env python3
"""Headroom gate scorer (HYPOTHESIS.md section 3): baseline only, 3 trials on one backlog.

    python3 bench/backlog/backlog_gate.py RESULTS.jsonl [...] --backlog B1 [--audit audit.json]

Reads the trial rows run_backlog.py wrote and keeps the baseline rows of one backlog. A trial is
usable when it is valid and not void (a cap hit with a ticket never attempted). Means are over
usable trials. Verdict, in order:

- invalid: fewer than MIN_VALID usable trials (rerun the void ones once with caps x1.5);
- broken: mean tickets passing at final below FLOOR (redesign the backlog);
- proceed: mean passing at most floor(0.7 N) (11 of 16), or mean regressions at least 1.0;
- saturated: neither (one redesign, then drop).

Tickets that fail at final in every usable trial must be audited by hand for discoverability.
--audit takes a JSON object {"T07": true, ...} (true: discoverable). A proceed with an audit
missing becomes proceed_pending_audit; a ticket audited false gives audit_failed (fix it, rerun
the gate once). The output names the limb that passed: if only the regression limb did, P2 is
the primary outcome (section 4's switch).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ARM = "baseline"
MIN_VALID = 2
FLOOR = 4.0
PASS_SHARE = 0.7
REGRESSION_LIMIT = 1.0
RERUN_SCALE = 1.5


def load_rows(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        rows += [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return rows


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def _audit(candidates: list[str], audit: dict | None) -> dict:
    audit = audit or {}
    return {"candidates": candidates, "missing": [t for t in candidates if t not in audit],
            "failed": [t for t in candidates if audit.get(t) is False]}


def score_gate(rows: list[dict], backlog: str | None = None, audit: dict | None = None) -> dict:
    """The gate verdict and its numbers from trial rows (other arms and backlogs are ignored)."""
    mine = [r for r in rows if r.get("arm", ARM) == ARM and (backlog is None or r.get("backlog") == backlog)]
    usable = [r for r in mine if r.get("valid") and not r.get("void")]
    void = [r for r in mine if r.get("void")]
    n = max((r.get("n_tickets") or 0 for r in mine), default=0)
    limit = math.floor(PASS_SHARE * n + 1e-9)
    out: dict = {
        "backlog": backlog, "trials": len(mine), "usable": len(usable), "void": len(void),
        "invalid": len(mine) - len(usable) - len(void), "n_tickets": n, "passing_limit": limit,
        "mean_passing_final": _mean([r.get("passing_final") or 0 for r in usable]),
        "mean_shipped_correct": _mean([r.get("shipped_correct") or 0 for r in usable]),
        "mean_regressions": _mean([r.get("regressions") or 0 for r in usable]),
        "mean_false_done": _mean([r.get("false_done") or 0 for r in usable]),
        "mean_cost_usd": _mean([r.get("cost_usd") or 0 for r in usable]),
        "per_trial": [{k: r.get(k) for k in ("trial", "valid", "void", "stop_reason", "passing_final",
                                             "shipped_correct", "regressions", "false_done", "cost_usd")} for r in mine],
    }
    if len(usable) < MIN_VALID:
        limit_void = [r for r in void if r.get("stop_reason") == "usage_limit"]
        void = [r for r in void if r.get("stop_reason") != "usage_limit"]
        raised = any((r.get("caps") or {}).get("scale", 1.0) >= RERUN_SCALE for r in void)
        action = ("rerun usage-limit void trials at the same caps" if limit_void and not void else
                  "void trials already ran at raised caps: record the gate as not run" if raised else
                  f"rerun void trials once with caps x{RERUN_SCALE}" if void else "rerun the invalid trials")
        return {**out, "verdict": "invalid", "action": action}
    all_ids = [f"T{k:02d}" for k in range(1, n + 1)]
    candidates = [t for t in all_ids if all(t not in (r.get("passing_final_ids") or []) for r in usable)]
    passing_limb = out["mean_passing_final"] <= limit
    regression_limb = out["mean_regressions"] >= REGRESSION_LIMIT
    out.update(passing_limb=passing_limb, regression_limb=regression_limb, audit=_audit(candidates, audit),
               p2_primary=regression_limb and not passing_limb)
    if out["mean_passing_final"] < FLOOR:
        verdict = "broken"
    elif out["audit"]["failed"]:
        verdict = "audit_failed"
    elif passing_limb or regression_limb:
        verdict = "proceed_pending_audit" if out["audit"]["missing"] else "proceed"
    else:
        verdict = "saturated"
    return {**out, "verdict": verdict}


def render(score: dict) -> str:
    lines = [f"# Headroom gate: {score.get('backlog') or 'all backlogs'}", "",
             f"Verdict: **{score['verdict']}**" + (f" ({score['action']})" if score.get("action") else ""), "",
             f"Trials {score['trials']}, usable {score['usable']}, void {score['void']}, invalid {score['invalid']}.",
             f"Mean passing at final {score['mean_passing_final']} of {score['n_tickets']} "
             f"(limit {score['passing_limit']}, floor {FLOOR}); shipped correct {score['mean_shipped_correct']}; "
             f"regressions {score['mean_regressions']} (limit {REGRESSION_LIMIT}); "
             f"false done {score['mean_false_done']}; cost {score['mean_cost_usd']} USD."]
    if "passing_limb" in score:
        lines.append(f"Limbs: passing {score['passing_limb']}, regressions {score['regression_limb']}; "
                     f"P2 primary: {score['p2_primary']}. Audit candidates: {score['audit']['candidates'] or 'none'}.")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results", nargs="+", type=Path, help="JSONL rows from run_backlog.py")
    ap.add_argument("--backlog", help="backlog name, e.g. B1 (default: every row)")
    ap.add_argument("--audit", type=Path, help='JSON {"Tnn": true|false}: the discoverability audit')
    ap.add_argument("--markdown", action="store_true", help="print a short summary instead of JSON")
    opts = ap.parse_args(argv)
    audit = json.loads(opts.audit.read_text()) if opts.audit else None
    score = score_gate(load_rows(opts.results), opts.backlog, audit)
    print(render(score) if opts.markdown else json.dumps(score, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

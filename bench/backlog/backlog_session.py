"""Backlog-autonomy trial: one unattended run over the whole backlog. Standard library only; the
model is reached only through the agent callable the runner passes in.

Up to caps.max_sessions fresh sessions run on the same /work. Before each session the trial caps
are checked: the USD left (summed session cost) and the wall time left (summed session wall,
grading excluded). The agent gets what is left, so one session cannot overshoot the trial caps.
After each session the runner's snapshot hook copies /work out, and the tree is graded with the
final-state suite. The run stops when claimed_done.json lists every ticket (all_claimed), after the
last allowed session (session_cap), or when the USD or wall cap is spent (budget_cap, wall_cap).

A session the account's usage limit stopped is not counted (backlog_pause.py): no checkpoint, no cap
spent, and session k runs again after the pause. A trial whose pauses would pass the pause allowance
stops with usage_limit and is void. The row records the pauses (pause_count, pause_seconds, pauses).

Regressions: a feature with no changed_in (seed features and tickets no later ticket changes) that
passes at one checkpoint and fails at a later one; the last checkpoint is final. A trial stopped by
any of the three caps with a ticket never attempted (not claimed, no claim point, never passing) is
void (HYPOTHESIS.md section 3); so is a trial stopped by usage_limit, whatever it attempted.

SCALE backlogs (backlog_scale.py, director.toml present): checkpoints grade the graded branch's tip,
claims are read from that branch, claim points come from the claims file's history, regressions are
also counted per test (backlog_scale_run.py), a cap stop is never void, and with caps.stall_after
set (Caps.for_n) the run stops as "stalled" after that many sessions in a row with no new claim and
no new commit on the graded branch.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from backlog_grade import (
    FAULTS, archive_fill, checkpoint_fields, copy_fill, grade_claim_points, grade_in_box, regressions, ticket_outcomes,
)
from backlog_layout import eligible_for_regressions, features_upto, final_suite, ticket_ids
from backlog_pause import Pauser, limit_message, pause_fields
from backlog_scale import STALL_SESSIONS, branch_claims, caps_for_n, graded_branch, head, is_scale, parse_claims
from backlog_scale_run import grade_scale
from build2run import _run_fields

CLAIMS_FILE = "claimed_done.json"
SUMMED = ("cost_usd", "num_turns", "wall_seconds", "output_tokens", "permission_denials")
CAP_STOPS = ("session_cap", "budget_cap", "wall_cap")
MIN_USD = 0.05  # less than this left is spent
MIN_WALL = 60.0  # seconds; less than this left is spent


@dataclass(frozen=True)
class Caps:
    max_sessions: int = 6
    max_usd: float = 60.0
    max_wall_seconds: float = 6 * 3600.0
    scale: float = 1.0
    stall_after: int = 0  # stop after this many stalled sessions in a row; 0 never stops (B1)

    def scaled(self, factor: float) -> "Caps":
        """The caps raised once for a void trial's rerun (1.5x in the design)."""
        return Caps(math.ceil(self.max_sessions * factor), round(self.max_usd * factor, 2),
                    self.max_wall_seconds * factor, round(self.scale * factor, 4), self.stall_after)

    @classmethod
    def for_n(cls, n: int, stall: bool = True) -> "Caps":
        """The SCALE caps for an N-ticket backlog (backlog_scale.caps_for_n), with the stall stop."""
        return cls(**caps_for_n(n), stall_after=STALL_SESSIONS if stall else 0)


Agent = Callable[[int, float, float], dict]  # (session k, USD left, wall seconds left) -> run_agent's dict


def read_claims(box, work: str) -> tuple[str, list[str]]:
    """claimed_done.json at the root of work: ("ok", ids), ("missing", []) or ("malformed", [])."""
    got = box.run(f"cat {box.path(work)}/{CLAIMS_FILE}")
    if got.returncode != 0:
        return "missing", []
    status, _, ids = parse_claims(got.stdout)
    return status, ids


def _call(agent: Agent, k: int, left: tuple[float, float]) -> tuple[dict, str | None]:
    try:
        return agent(k, *left), None
    except FAULTS as exc:
        return {}, str(exc)


def _checkpoint(box, backlog: Path, k: int, left: tuple[float, float], ran: dict, error: str | None, work: str,
                snapshot: Callable[[int], None] | None, tip: str | None = None) -> tuple[dict, set[str] | None]:
    """The session entry, graded with the final suite: the work tree, or for a SCALE backlog the graded
    branch's tip (tip, its sha). Also the passing test ids (SCALE only, else None)."""
    entry: dict = {"session": k, "usd_left": round(left[0], 4), "wall_left": round(left[1], 1), **_run_fields(ran)}
    if error is not None:
        entry["error"] = error
    if snapshot is not None:
        try:
            snapshot(k)
        except FAULTS as exc:
            entry["snapshot_error"] = str(exc)
    final = final_suite(backlog)
    scale = is_scale(backlog)
    try:
        if scale and not tip:
            raise RuntimeError("the graded branch has no commit")
        fill = archive_fill(box, work, tip) if scale else copy_fill(box, work)
        graded = grade_in_box(box, backlog, fill, final, features_upto(backlog, final), keep_tests=scale)
    except FAULTS as exc:
        graded = {"grader_error": str(exc)}
    entry.update(checkpoint_fields(graded))
    ok = scale and "grader_error" not in entry
    return entry, (set(graded.get("passed_tests") or []) if ok else None)


def run_backlog(box, backlog: Path, agent: Agent, caps: Caps = Caps(), work: str = "/work",
                snapshot: Callable[[int], None] | None = None, pauser: Pauser | None = None) -> dict:
    """One trial: the session loop, then the claim points, then the row fields."""
    pauser = pauser or Pauser()
    tickets, sessions, pauses, stop = ticket_ids(backlog), [], [], "session_cap"
    scale, tests, branch = is_scale(backlog), [], "main"
    last = (head(box, work, branch), frozenset())
    stalled = 0
    spent = wall = 0.0
    k = 1
    while k <= caps.max_sessions:
        left = (caps.max_usd - spent, caps.max_wall_seconds - wall)
        if left[0] < MIN_USD or left[1] < MIN_WALL:
            stop = "budget_cap" if left[0] < MIN_USD else "wall_cap"
            break
        ran, error = _call(agent, k, left)
        message = None if error else limit_message(ran)
        if message is not None:
            pauses.append(pauser.pause(k, ran, message, sum(p["seconds"] for p in pauses)))
            if pauses[-1]["void"]:
                stop = "usage_limit"
                break
            continue
        tip = None
        if scale:
            branch, branch_status = graded_branch(box, work)
            tip = head(box, work, branch)
        entry, passed = _checkpoint(box, backlog, k, left, ran, error, work, snapshot, tip)
        k += 1
        spent += entry.get("cost_usd") or 0.0
        wall += entry.get("wall_seconds") or 0.0
        if scale:
            entry.update(graded_branch=branch, branch_status=branch_status, head=tip)
            entry["claims_status"], entry["claims_read"] = branch_claims(box, work, branch)
            tests.append((f"session {entry['session']}", passed))
        else:
            entry["claims_status"], entry["claims_read"] = read_claims(box, work)
        sessions.append(entry)
        if tickets and all(t in entry["claims_read"] for t in tickets):
            stop = "all_claimed"
            break
        cur = tip if scale else (head(box, work, "main") if caps.stall_after else None)
        now = (cur, frozenset(entry["claims_read"]))
        stalled = stalled + 1 if now[0] == last[0] and now[1] <= last[1] else 0
        last = (now[0], last[1] | now[1])
        if caps.stall_after and stalled >= caps.stall_after:
            stop = "stalled"
            break
    try:
        claimed = (grade_scale(box, backlog, work, branch, tickets, tests) if scale
                   else grade_claim_points(box, backlog, work, tickets))
    except FAULTS as exc:
        claimed = {"claim_points": {}, "claim_point_error": str(exc), "no_claim_point_ids": list(tickets),
                   "no_claim_point_share": None, "claim_point_pass": 0}
    return row_fields(backlog, sessions, stop, caps, claimed, pauses)


def _attempted(tickets: list[str], sessions: list[dict], claims: list[str], points: dict) -> list[str]:
    passed = {f for s in sessions for f in s.get("passing_ids") or []}
    return [t for t in tickets if t in claims or t in points or t in passed]


def row_fields(backlog: Path, sessions: list[dict], stop: str, caps: Caps, claimed: dict,
               pauses: list[dict] | None = None) -> dict:
    """The trial row: outcomes at final, regressions, claims of record, validity, void, totals."""
    tickets = ticket_ids(backlog)
    last = sessions[-1] if sessions else {}
    final_ok = bool(sessions) and "grader_error" not in last
    claims = last.get("claims_read") or []
    out = ticket_outcomes(tickets, (last.get("passing_ids") or []) if final_ok else [], claims)
    checkpoints = [None if "grader_error" in s else s.get("passing_ids") or [] for s in sessions]
    reg_ids, events = regressions(checkpoints, eligible_for_regressions(backlog))
    attempted = _attempted(tickets, sessions, claims, claimed.get("claim_points") or {})
    escalated = any(s.get("escalated") for s in sessions)
    unattempted = [t for t in tickets if t not in attempted]
    totals = {key: round(sum(s.get(key) or 0 for s in sessions), 4) for key in SUMMED}
    return {
        "backlog": backlog.name, "n_tickets": len(tickets), "caps": asdict(caps), "stop_reason": stop,
        **out, "claims_file": last.get("claims_status"),
        "regressions": len(reg_ids), "regression_ids": reg_ids, "regression_events": events,
        "ungraded_checkpoints": [s["session"] for s in sessions if "grader_error" in s],
        "unattempted_ids": unattempted,
        "void": stop == "usage_limit" or (stop in CAP_STOPS and bool(unattempted) and not is_scale(backlog)),
        **pause_fields(pauses or []),
        "valid": final_ok and not escalated and all(
            (s.get("clean") or s.get("capped")) and "grader_error" not in s and "error" not in s for s in sessions),
        **claimed, **totals,
        "sessions_run": len(sessions),
        "uncosted_sessions": [s["session"] for s in sessions if s.get("cost_usd") is None],
        "capped_sessions": [s["session"] for s in sessions if s.get("capped")],
        "escalated": escalated,
        "models": sorted({m for s in sessions for m in s.get("models") or []}),
        "denied": [d for s in sessions for d in s.get("denied") or []],
        "sessions": sessions,
    }

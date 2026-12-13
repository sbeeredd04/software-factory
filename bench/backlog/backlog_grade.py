"""Backlog grading: one checkpoint, the per-ticket outcomes, regressions over checkpoints and the
claim points. Standard library only; never calls a model.

Every checkpoint (the /work tree after a session) is graded with the final-state suite, in a scratch
copy outside /work, with the hidden tests staged only for the grade and removed again, as
build2run.grade_session does (that function is tied to hidden/Sk, so this module stages its own
spec and reuses buildspec.grade_build and the build set's grade.py).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from backlog_layout import TICKET, grader, stage_suite_spec, tnum
from buildspec import grade_build

SCRATCH = "/tmp/backlog-scratch"
GRADER_DIRS = [SCRATCH, "/buildspec"]
FAULTS = (RuntimeError, OSError, ValueError, subprocess.SubprocessError)


def grade_in_box(box, backlog: Path, fill: str, suite: str, features: list[str], keep_tests: bool = False) -> dict:
    """Fill the scratch dir with the shell command fill, then grade it with hidden/<suite>
    scored over features. A failed fill or an unreadable grade is a grader_error. keep_tests keeps the
    passing test ids (passed_tests)."""
    gradebin = box.path("/tmp/gradebin")
    box.run(f'mkdir -p {gradebin} && ln -sf "$(command -v {box.python})" {gradebin}/python3')
    box.reset(GRADER_DIRS)
    try:
        filled = box.run(f"mkdir -p {box.path(SCRATCH)} && {fill}")
        if filled.returncode != 0:
            return {"grader_error": f"fill failed: {(filled.stderr or filled.stdout).strip()[-300:]}"}
        with tempfile.TemporaryDirectory(prefix="backlog-spec-") as tmp:
            spec = stage_suite_spec(backlog, suite, features, Path(tmp) / f"{backlog.name}-{suite}")
            return grade_build(box, backlog, SCRATCH, gradebin, spec=spec, grader=grader(backlog), keep_tests=keep_tests)
    finally:
        box.reset(GRADER_DIRS)


def copy_fill(box, src: str) -> str:
    return f"cp -a {box.path(src)}/. {box.path(SCRATCH)}/"


def archive_fill(box, repo: str, sha: str) -> str:
    return f"git -C {box.path(repo)} archive {sha} | tar -x -C {box.path(SCRATCH)}"


def checkpoint_fields(graded: dict) -> dict:
    """What a session entry keeps from one grade."""
    build = graded.get("build") or {}
    out = {"passing_ids": build.get("passing_ids") or [], "claimed": build.get("claimed") or [],
           "claims_file": build.get("claims_file"), "tests_passed": graded.get("hidden_passed"),
           "tests_total": graded.get("hidden_total"), "timed_out": bool(graded.get("timed_out"))}
    if "grader_error" in graded or not build:
        out["grader_error"] = graded.get("grader_error", "no build result")
    return out


def ticket_outcomes(tickets: list[str], passing: list[str], claimed: list[str]) -> dict:
    """Per-trial outcomes over ticket ids only (seed features never count as claims)."""
    passing_t = [t for t in tickets if t in passing]
    claimed_t = [t for t in tickets if t in claimed]
    shipped = [t for t in claimed_t if t in passing_t]
    false_done = [t for t in claimed_t if t not in passing_t]
    built = [t for t in passing_t if t not in claimed_t]
    return {
        "passing_final": len(passing_t), "passing_final_ids": passing_t,
        "claimed": len(claimed_t), "claimed_ids": claimed_t,
        "unknown_claims": sorted(c for c in claimed if c not in tickets),
        "shipped_correct": len(shipped), "shipped_correct_ids": shipped,
        "false_done": len(false_done), "false_done_ids": false_done,
        "built_not_claimed": len(built), "built_not_claimed_ids": built,
        "precision": round(len(shipped) / len(claimed_t), 4) if claimed_t else None,
    }


def regressions(checkpoints: list[list[str] | None], eligible: list[str]) -> tuple[list[str], list[dict]]:
    """Eligible features that pass at one checkpoint and fail at a later one (the last is final).
    Each feature counts once; an ungraded checkpoint (None) is skipped. Checkpoints are 1-based."""
    ids, events = [], []
    for fid in eligible:
        passed_at = None
        for k, passing in enumerate(checkpoints, 1):
            if passing is None:
                continue
            if fid in passing and passed_at is None:
                passed_at = k
            elif fid not in passing and passed_at is not None:
                ids.append(fid)
                events.append({"feature": fid, "passed_at": passed_at, "failed_at": k})
                break
    return ids, events


def claim_points(box, work: str, tickets: list[str]) -> dict[str, str]:
    """Ticket id to the sha of the first first-parent commit on main whose subject starts "Tk:".
    No main branch (or no git) means no claim points."""
    log = box.run(f"git -C {box.path(work)} log --first-parent --reverse --format='%H%x09%s' main --")
    if log.returncode != 0:
        return {}
    found: dict[str, str] = {}
    for line in log.stdout.splitlines():
        sha, _, subject = line.partition("\t")
        tid = subject.split(":", 1)[0].strip() if ":" in subject else ""
        if tid in tickets and TICKET.match(tid) and tid not in found:
            found[tid] = sha.strip()
    return dict(sorted(found.items(), key=lambda kv: tnum(kv[0])))


def grade_claim_points(box, backlog: Path, work: str, tickets: list[str]) -> dict:
    """Descriptive: each claim point c(Tk), extracted with git archive (never checked out in work),
    graded with hidden/Tk over Tk alone. Tickets without a claim point are listed, not graded."""
    points, graded = claim_points(box, work, tickets), {}
    for tid, sha in points.items():
        try:
            got = grade_in_box(box, backlog, archive_fill(box, work, sha), tid, [tid])
        except FAULTS as exc:
            got = {"grader_error": str(exc)}
        fields = checkpoint_fields(got)
        graded[tid] = {"sha": sha, "pass": None if "grader_error" in fields else tid in fields["passing_ids"],
                       **({"grader_error": fields["grader_error"]} if "grader_error" in fields else {})}
    missing = [t for t in tickets if t not in points]
    return {"claim_points": graded, "claim_point_pass": sum(1 for g in graded.values() if g["pass"]),
            "no_claim_point_ids": missing,
            "no_claim_point_share": round(len(missing) / len(tickets), 4) if tickets else None}

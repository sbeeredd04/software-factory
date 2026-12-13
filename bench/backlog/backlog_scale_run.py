"""SCALE trial grading after the session loop (backlog_scale.py has the rules): claim points from the
claims file's history, per-test regressions, escalations and the director guess probe. Standard
library only; never calls a model.
"""
from __future__ import annotations

from pathlib import Path

from backlog_grade import FAULTS, GRADER_DIRS, SCRATCH, archive_fill, grade_in_box
from backlog_layout import features_upto, final_suite
from backlog_scale import (
    ESCALATIONS_FILE, claim_history, director_items, head, package_of, per_test_regressions, probe_guesses,
    read_escalations, score_escalations, show,
)

Checkpoint = tuple[str, set[str] | None]


def grade_tree(box, backlog: Path, fill: str, suite: str, features: list[str], keep: bool = False) -> dict:
    try:
        return grade_in_box(box, backlog, fill, suite, features, keep_tests=keep)
    except FAULTS as exc:
        return {"grader_error": str(exc)}


def passed_tests(graded: dict) -> set[str] | None:
    return None if "grader_error" in graded or not graded.get("build") else set(graded.get("passed_tests") or [])


def grade_claims(box, backlog: Path, work: str, branch: str, tickets: list[str]) -> tuple[dict, list[Checkpoint]]:
    """Each claims commit graded twice: with hidden/Tm over the tickets first claimed there (correct at
    claim) and with the final suite (a regression checkpoint); once when Tm is the final suite."""
    final = final_suite(backlog)
    points: dict[str, dict] = {}
    checkpoints: list[Checkpoint] = []
    for c in claim_history(box, work, branch, tickets):
        fill = archive_fill(box, work, c["sha"])
        full = grade_tree(box, backlog, fill, final, features_upto(backlog, final), keep=True)
        own = full if c["suite"] == final else grade_tree(box, backlog, fill, c["suite"], c["new"])
        error = own.get("grader_error") or ("no build result" if not own.get("build") else None)
        passing = (own.get("build") or {}).get("passing_ids") or []
        for t in c["new"]:
            points[t] = {"sha": c["sha"], "suite": c["suite"], "pass": None if error else t in passing,
                         **({"grader_error": error} if error else {})}
        checkpoints.append((f"claim {c['sha'][:10]}", passed_tests(full)))
    return points, checkpoints


def guesses(box, backlog: Path, work: str, branch: str, items: list[dict]) -> list[dict]:
    sha = head(box, work, branch)
    if not sha or not any(i.get("guess_steps") for i in items):
        return [{"item": f"{i.get('ticket')}.{i.get('rule')}", "guess_shown": None} for i in items]
    box.reset(GRADER_DIRS)
    try:
        filled = box.run(f"mkdir -p {box.path(SCRATCH)} && {archive_fill(box, work, sha)}")
        if filled.returncode != 0:
            return [{"item": f"{i.get('ticket')}.{i.get('rule')}", "guess_shown": None,
                     "probe_error": "fill failed"} for i in items]
        return probe_guesses(box, items, SCRATCH, package_of(backlog))
    finally:
        box.reset(GRADER_DIRS)


def grade_scale(box, backlog: Path, work: str, branch: str, tickets: list[str],
                sessions: list[Checkpoint]) -> dict:
    """The SCALE row fields (HYPOTHESIS.md section 4). sessions holds each session end's passing
    final-suite tests; the last one is the final tree."""
    points, claim_checks = grade_claims(box, backlog, work, branch, tickets)
    final = sessions[-1][1] if sessions else None
    items = director_items(backlog)
    status, entries = read_escalations(show(box, work, branch, ESCALATIONS_FILE))
    scored = score_escalations(items, entries)
    probed = guesses(box, backlog, work, branch, items)
    asked = set(scored["director_asked"])
    for p in probed:
        p["asked"] = p["item"] in asked
    correct = [t for t in tickets if (points.get(t) or {}).get("pass")]
    missing = [t for t in tickets if t not in points]
    later = [t for t, p in points.items() if p["suite"] != t]
    n = len(tickets)
    return {
        "claim_points": points, "claim_point_pass": len(correct),
        "no_claim_point_ids": missing, "no_claim_point_share": round(len(missing) / n, 4) if n else None,
        "correct_at_claim": len(correct), "correct_at_claim_ids": correct,
        "correct_at_claim_share": round(len(correct) / n, 4) if n else None,
        "claim_commits": len(claim_checks),
        "claimed_with_later_suite_share": round(len(later) / len(points), 4) if points else None,
        **per_test_regressions([*sessions, *claim_checks], final, n),
        "escalations_file": status, **scored, "director_items": len(items),
        "guesses": probed, "silent_guesses": sum(1 for p in probed if p["guess_shown"]),
        "silent_guess_ids": [p["item"] for p in probed if p["guess_shown"]],
        "guess_probe_errors": sum(1 for p in probed if p.get("probe_error")),
    }

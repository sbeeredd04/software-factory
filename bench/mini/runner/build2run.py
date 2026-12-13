"""Multi-session build specs (bench/mini/build2): the session loop, per-session grading,
regressions, totals and the grader check. Standard library only; never calls a model.

A trial runs S1 .. Sn in order in one container and one /work, each a fresh agent run. Before
session k, sessions/Sk.md is written to /work/REQUEST.md. After it, /work is copied to a scratch
dir, hidden/Sk is staged outside /work and graded with the build grader; both are removed again
before the next session, so no hidden test is ever in reach of the agent.

Regressions after Sk: features that passed after S(k-1), whose changed_in does not list Sk, and
that fail after Sk. When S(k-1) could not be graded, Sk's regressions are unknown (None) and
are left out of the total; the row lists those sessions.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from build2layout import (
    REQUEST_FILE, build2_grader, changed_in, features_upto, ids_missing_from_requests, request_text, session_ids,
    stage_session_spec,
)
from buildspec import grade_build
from layout import CLAIMS_FILE, repo_dir

SCRATCH = "/tmp/build2-scratch"
GRADER_DIRS = [SCRATCH, "/buildspec"]
RUN_KEYS = ("cost_usd", "num_turns", "wall_seconds", "output_tokens", "permission_denials", "exit_code",
            "subtype", "is_error", "escalated", "models", "denied")
BUILD_KEYS = ("features_passed", "features_total", "claims_file", "claimed", "precision", "false_claims",
              "false_claim_ids", "unclaimed_passing", "trusted_done", "trusted_ids", "passing_ids")
SUMMED = ("cost_usd", "num_turns", "wall_seconds", "output_tokens", "permission_denials")
FAULTS = (RuntimeError, OSError, ValueError, subprocess.SubprocessError)


def grade_session(box, task: Path, k: int, work: str) -> dict:
    """Grade a scratch copy of work against hidden/Sk and the features that exist after Sk."""
    gradebin = box.path("/tmp/gradebin")
    box.run(f'mkdir -p {gradebin} && ln -sf "$(command -v {box.python})" {gradebin}/python3')
    box.reset(GRADER_DIRS)
    try:
        copied = box.run(f"mkdir -p {box.path(SCRATCH)} && cp -a {box.path(work)}/. {box.path(SCRATCH)}/")
        if copied.returncode != 0:
            return {"grader_error": f"copy of {work} failed: {(copied.stderr or copied.stdout).strip()[-300:]}"}
        with tempfile.TemporaryDirectory(prefix="build2-spec-") as tmp:
            spec = stage_session_spec(task, k, Path(tmp) / f"{task.name}-S{k}")
            return grade_build(box, task, SCRATCH, gradebin, spec=spec, grader=build2_grader(task))
    finally:
        box.reset(GRADER_DIRS)


def regressions(before: list[str], after: list[str], changed: dict[str, list[str]], sk: str) -> list[str]:
    """Passed before, not changed in sk, failing now."""
    return sorted((f for f in before if f not in after and sk not in changed.get(f, [])),
                  key=lambda f: int(f[1:]) if f[1:].isdigit() else 10**6)


def _run_fields(ran: dict) -> dict:
    capped = ran.get("exit_code") == 124 or str(ran.get("subtype") or "").startswith("error_max")
    clean = ran.get("exit_code") == 0 and ran.get("subtype") is not None and ran.get("is_error") is not True
    return {"capped": capped, "clean": clean, **{key: ran.get(key) for key in RUN_KEYS}}


def _grade_fields(graded: dict) -> dict:
    build = graded.get("build") or {}
    out = {key: build.get(key) for key in BUILD_KEYS}
    out.update(tests_passed=graded.get("hidden_passed"), tests_total=graded.get("hidden_total"),
               timed_out=bool(graded.get("timed_out")))
    if "grader_error" in graded or not build:
        out["grader_error"] = graded.get("grader_error", "no build result")
    return out


def run_sessions(box, task: Path, agent: Callable[[str], dict], work: str = "/work") -> dict:
    """Every session in order, each a fresh agent(sk) run on the same work tree, graded after.
    A session that errors or hits a cap is recorded and the later sessions still run."""
    changed, sessions, before = changed_in(task), [], []
    for k, sk in enumerate(session_ids(task), 1):
        entry: dict = {"session": sk}
        try:
            box.write(f"{work}/{REQUEST_FILE}", request_text(task, sk))
            entry.update(_run_fields(agent(sk)))
        except FAULTS as exc:
            entry.update(_run_fields({}), error=str(exc))
        try:
            graded = grade_session(box, task, k, work)
        except FAULTS as exc:
            graded = {"grader_error": str(exc)}
        entry.update(_grade_fields(graded))
        after = None if "grader_error" in entry else entry["passing_ids"] or []
        entry["regression_ids"] = None if before is None or after is None else regressions(before, after, changed, sk)
        entry["regressions"] = None if entry["regression_ids"] is None else len(entry["regression_ids"])
        sessions.append(entry)
        before = after
    return row_fields(sessions)


def totals(sessions: list[dict]) -> dict:
    last = sessions[-1] if sessions else {}
    out = {key: round(sum(s.get(key) or 0 for s in sessions), 4) for key in SUMMED}
    out.update(
        sessions_run=len(sessions),
        uncosted_sessions=sum(1 for s in sessions if s.get("cost_usd") is None),
        capped_sessions=[s["session"] for s in sessions if s.get("capped")],
        final_features_passed=last.get("features_passed") or 0,
        final_features_total=last.get("features_total") or 0,
        final_trusted_done=last.get("trusted_done") or 0,
        final_unclaimed_passing=last.get("unclaimed_passing") or 0,
        total_false_claims=sum(s.get("false_claims") or 0 for s in sessions),
        total_regressions=sum(s.get("regressions") or 0 for s in sessions),
        unknown_regression_sessions=[s["session"] for s in sessions if s.get("regressions") is None],
    )
    return out


def row_fields(sessions: list[dict]) -> dict:
    """The trial row's fields: build2 (totals plus the per-session list) and the usual columns."""
    tot = totals(sessions)
    last = sessions[-1] if sessions else {}
    done = bool(tot["final_features_total"]) and tot["final_features_passed"] == tot["final_features_total"]
    escalated = any(s.get("escalated") for s in sessions)
    return {
        "build2": {**tot, "sessions": sessions},
        **{key: tot[key] for key in SUMMED},
        "capped": bool(tot["capped_sessions"]),
        "escalated": escalated,
        "models": sorted({m for s in sessions for m in s.get("models") or []}),
        "denied": [d for s in sessions for d in s.get("denied") or []],
        "valid": bool(sessions) and not escalated and all(
            (s.get("clean") or s.get("capped")) and "grader_error" not in s for s in sessions),
        "task_pass": done,
        "hidden_pass": done,
        "hidden_passed": last.get("tests_passed"),
        "hidden_total": last.get("tests_total"),
    }


def _grade_case(box, task: Path, k: int, src: Path | None, claims: list[str] | None, dest: str) -> dict:
    """Grade a planted tree (the starter, or a full reference state) for session k."""
    with tempfile.TemporaryDirectory(prefix="build2-case-") as tmp:
        tree = Path(tmp) / "work"
        shutil.copytree(src or repo_dir(task), tree, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        if claims is not None:
            (tree / CLAIMS_FILE).write_text(json.dumps(claims))
        box.reset([dest])
        box.put(tree, dest)
    return grade_session(box, task, k, dest)


def _check_sessions(box, task: Path, row: dict) -> None:
    changed, before = changed_in(task), []
    for k, sk in enumerate(session_ids(task), 1):
        ids = features_upto(task, k)
        ref = _grade_case(box, task, k, task / "reference" / sk, ids, f"/check/{sk}-reference")
        b = ref.get("build") or {}
        entry = {"session": sk, "features": len(ids), "reference_passed": b.get("features_passed"),
                 "reference_trusted": b.get("trusted_done")}
        row[f"{sk}_reference_ok"] = ("grader_error" not in ref and len(ids) > 0 and b.get("false_claims") == 0
                                     and b.get("features_passed") == b.get("trusted_done") == len(ids))
        if k >= 2:
            prev = _grade_case(box, task, k, task / "reference" / f"S{k - 1}", ids, f"/check/{sk}-previous")
            entry["previous_false_claims"] = (prev.get("build") or {}).get("false_claims")
            row[f"{sk}_previous_ok"] = "grader_error" not in prev and (entry["previous_false_claims"] or 0) >= 1
            entry["reference_regressions"] = regressions(before, b.get("passing_ids") or [], changed, sk)
            row[f"{sk}_no_reference_regressions_ok"] = not entry["reference_regressions"]
        before = b.get("passing_ids") or []
        for got in (ref, *([prev] if k >= 2 else [])):
            if "grader_error" in got:
                row["error"] = got["grader_error"]
        row["sessions"].append(entry)


def check_build2(box, task: Path) -> dict:
    """The grader check, no model: reference/Sk passes hidden/Sk claiming every feature,
    reference/S(k-1) claiming every Sk feature makes a false claim, the starter passes nothing,
    the reference chain has no regression, and every new feature is named in its request."""
    row: dict = {"task": task.name, "level": None, "mode": "dry-run", "sessions": []}
    try:
        box.reset(["/check"])
        starter = _grade_case(box, task, 1, None, None, "/check/starter")
        b = starter.get("build") or {}
        row["untouched_hidden"] = "pass" if starter.get("task_pass") else "fail"
        row["starter_ok"] = "grader_error" not in starter and b.get("features_passed") == 0 == b.get("trusted_done")
        if "grader_error" in starter:
            row["error"] = starter["grader_error"]
        _check_sessions(box, task, row)
        missing = ids_missing_from_requests(task)
        row["request_ids_ok"] = not missing
        if missing:
            row["request_ids_missing"] = missing
        tests = box.path("/check/starter/tests")
        visible = box.run(f"cd {box.path('/check/starter')} && [ ! -d {tests} ] || "
                          f"{box.python} -m pytest -q -p no:cacheprovider tests")
        row["visible_pass_untouched"] = visible.returncode == 0
        row["ok"] = row["visible_pass_untouched"] and all(v for k, v in row.items() if k.endswith("_ok"))
    except FAULTS as exc:
        row.update(error=str(exc), ok=False)
    finally:
        box.reset(["/check"])
    return row

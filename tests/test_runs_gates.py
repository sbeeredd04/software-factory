"""`factory run` gates, every legal edge, budget retry and claim races (ARCHITECTURE.md AD-7, AD-8, AD-10)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, RED
from test_runs import EXPECTED, LATER, S, T, advance, record_file, start, verdict


def make_examples(project: Path) -> Path:
    examples = project / ".factory" / "tickets" / T / "examples"
    examples.mkdir(parents=True, exist_ok=True)
    (examples / "accept-basic.md").write_text(RED, encoding="utf-8")
    (examples / "reject-empty.md").write_text(RED, encoding="utf-8")
    return examples


def ok(result) -> dict:
    code, data, _ = result
    assert code == 0, data
    return data


def freeze(cli, project: Path) -> None:
    make_examples(project)
    ok(cli(project, "freeze", T))


# Steps that reach each phase; ("freeze",) freezes the examples while in intake.
REACH: dict[str, list[tuple[str, ...]]] = {
    "ground": [],
    "intake": [("intake",)],
    "plan": [("plan",)],
    "build": [("plan",), ("build",)],
    "verify": [("plan",), ("build",), ("verify",)],
    "integrate": [("plan",), ("build",), ("verify",), ("verdict", "pass")],
    "report": [("plan",), ("build",), ("verify",), ("verdict", "pass"), ("report",)],
    "parked": [("intake",), ("parked",)],
}
# How to take a verify edge: verify only leaves through a verdict.
VERDICT_FOR = {"integrate": "pass", "build": "fail", "parked": "environment"}


def walk(cli, project: Path, tmp_path: Path, steps: list[tuple[str, ...]]) -> None:
    for step in steps:
        if step[0] == "verdict":
            ok(verdict(cli, project, tmp_path, step[1]))
        elif step[0] == "freeze":
            freeze(cli, project)
        else:
            ok(advance(cli, project, step[0]))


EDGES = [(src, dst) for src, targets in EXPECTED.items() for dst in sorted(targets)]


@pytest.mark.parametrize("src,dst", EDGES)
def test_every_legal_edge(cli, project, tmp_path, src, dst):
    start(cli, project)
    walk(cli, project, tmp_path, REACH[src])
    if src == "intake" and dst == "plan":
        freeze(cli, project)
    if src == "verify":
        data = ok(verdict(cli, project, tmp_path, VERDICT_FOR[dst]))
    else:
        data = ok(advance(cli, project, dst))
    assert data["phase"] == dst


# ---------- intake -> plan needs frozen examples ----------

def test_intake_to_plan_refused_until_frozen(cli, project):
    start(cli, project)
    ok(advance(cli, project, "intake"))
    before = record_file(project).read_bytes()
    code, data, _ = advance(cli, project, "plan")
    assert code == 1 and data["error"]["code"] == "not_frozen"
    assert record_file(project).read_bytes() == before


def test_intake_to_plan_refused_when_examples_changed(cli, project):
    start(cli, project)
    ok(advance(cli, project, "intake"))
    freeze(cli, project)
    (make_examples(project) / "accept-basic.md").write_text("weakened\n", encoding="utf-8")
    code, data, _ = advance(cli, project, "plan")
    assert code == 1 and data["error"]["code"] == "not_frozen"


# ---------- tier high needs approval of the proposed plan before build ----------

def raise_high(cli, project: Path) -> None:
    ok(cli(project, "run", "raise-tier", T, "high", "--session", S))


def test_high_tier_build_needs_approval(cli, project):
    start(cli, project)
    raise_high(cli, project)
    ok(advance(cli, project, "plan"))
    code, data, _ = advance(cli, project, "build")
    assert code == 1 and data["error"]["code"] == "approval_required"
    plan = "Add a check for duplicate entries"
    parked = ok(cli(project, "run", "advance", T, "parked", "--session", S,
                    "--question", "Approve the duplicate check?", "--plan", plan))
    ok(cli(project, "run", "advance", T, "ground", "--session", S, "--approve-plan", parked["plan_request"]["id"]))
    ok(advance(cli, project, "plan"))
    assert ok(cli(project, "run", "advance", T, "build", "--session", S, "--detail", plan))["phase"] == "build"


def test_answer_before_raise_does_not_approve(cli, project):
    start(cli, project)
    ok(advance(cli, project, "intake"))
    ok(advance(cli, project, "parked"))
    ok(cli(project, "run", "advance", T, "ground", "--session", S, "--answer", "Scope is fine"))
    raise_high(cli, project)
    ok(advance(cli, project, "plan"))
    code, data, _ = advance(cli, project, "build")
    assert code == 1 and data["error"]["code"] == "approval_required"


def test_park_without_answer_does_not_approve(cli, project):
    start(cli, project)
    raise_high(cli, project)
    ok(advance(cli, project, "plan"))
    ok(advance(cli, project, "parked"))
    ok(advance(cli, project, "ground"))
    ok(advance(cli, project, "plan"))
    code, data, _ = advance(cli, project, "build")
    assert code == 1 and data["error"]["code"] == "approval_required"


def test_build_escalates_to_parked_and_resumes_through_approval(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, REACH["build"])
    raise_high(cli, project)
    code, data, _ = cli(project, "run", "advance", T, "parked", "--session", S)
    assert code == 1 and data["error"]["code"] == "question_required"
    plan = "Add a lint job to CI"
    data = ok(cli(project, "run", "advance", T, "parked", "--session", S,
                  "--question", "Approve the CI change?", "--plan", plan))
    assert (data["phase"], data["history"][-1]["detail"]["from"]) == ("parked", "build")
    ok(cli(project, "run", "advance", T, "ground", "--session", S, "--approve-plan", data["plan_request"]["id"]))
    ok(advance(cli, project, "plan"))
    assert ok(cli(project, "run", "advance", T, "build", "--session", S, "--detail", plan))["phase"] == "build"


@pytest.mark.parametrize("extra,code_name", [
    (("--answer", "yes"), "resume_only"), (("--max-attempts", "2"), "resume_only"),
])
def test_resume_options_only_on_parked_to_ground(cli, project, extra, code_name):
    start(cli, project)
    code, data, _ = cli(project, "run", "advance", T, "plan", "--session", S, *extra)
    assert code == 1 and data["error"]["code"] == code_name


def test_empty_answer_refused(cli, project):
    start(cli, project)
    ok(advance(cli, project, "intake"))
    ok(advance(cli, project, "parked"))
    code, data, _ = cli(project, "run", "advance", T, "ground", "--session", S, "--answer", "  ")
    assert code == 1 and data["error"]["code"] == "invalid_answer"


@pytest.mark.parametrize("extra", [("--answer", "Approved"), ("--max-attempts", "9")])
def test_an_unattended_session_cannot_answer_its_own_question(cli, project, extra):
    start(cli, project)
    raise_high(cli, project)
    ok(advance(cli, project, "plan"))
    ok(advance(cli, project, "parked"))
    alone = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "alone"}
    code, data, _ = cli(project, "run", "advance", T, "ground", "--session", S, *extra, env=alone)
    assert code == 1 and data["error"]["code"] == "attended_only"
    assert ok(cli(project, "run", "show", T))["phase"] == "parked"


# ---------- a new budget after a budget park ----------

def test_new_budget_lets_a_fail_return_to_build(cli, project, tmp_path):
    start(cli, project, "--max-attempts", "1")
    walk(cli, project, tmp_path, REACH["verify"])
    ok(verdict(cli, project, tmp_path, "fail"))
    ok(advance(cli, project, "verify"))
    assert ok(verdict(cli, project, tmp_path, "fail"))["phase"] == "parked"
    data = ok(cli(project, "run", "advance", T, "ground", "--session", S,
                  "--answer", "Retry with two more attempts", "--max-attempts", "2"))
    assert data["attempts"] == 0 and data["budget"]["max_attempts"] == 2
    assert data["history"][-1]["detail"]["budget"] == {"max_attempts": 2, "previous": 1, "attempts_before": 2}
    walk(cli, project, tmp_path, [("plan",), ("build",), ("verify",)])
    data = ok(verdict(cli, project, tmp_path, "fail"))
    assert data["phase"] == "build" and data["attempts"] == 1


# ---------- claim races ----------

def _spawn(project: Path, session: str, env: dict) -> subprocess.Popen:
    full = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z", **env}
    full.pop("CLAUDE_PROJECT_DIR", None)
    return subprocess.Popen(
        [sys.executable, str(CLI), "--project", str(project), "run", "claim", T, "--session", session],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=full, cwd=project,
    )


def race(project: Path, sessions: list[str], env: dict) -> list[tuple[int, dict]]:
    procs = [_spawn(project, s, env) for s in sessions]
    results = []
    try:
        for proc in procs:
            out, _ = proc.communicate(timeout=60)
            results.append((proc.returncode, json.loads(out)))
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    return results


def _one_winner(results: list[tuple[int, dict]]) -> None:
    codes = sorted(code for code, _ in results)
    assert codes == [0] + [1] * (len(results) - 1), results
    assert all(data["error"]["code"] == "claimed_by_other" for code, data in results if code)


def test_concurrent_claims_on_fresh_record_one_winner(cli, project):
    ok(cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "abc"))
    results = race(project, [f"s{n}" for n in range(6)], {})
    _one_winner(results)
    winner = next(data for code, data in results if code == 0)
    lock = json.loads((project / ".factory" / "runs" / f"{T}.lock").read_text())
    assert lock["session"] == winner["claim"]["session"]


def test_concurrent_takeovers_of_expired_claim_one_winner(cli, project):
    start(cli, project)
    results = race(project, [f"s{n}" for n in range(6)], LATER)
    _one_winner(results)
    record = json.loads(record_file(project).read_text())
    assert [h["event"] for h in record["history"]].count("taken_over") == 1
    assert not list((project / ".factory" / "runs").glob("*.claim.tmp"))

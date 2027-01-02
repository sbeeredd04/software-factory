"""A changed approval scope must stop work even on the far side of a passing verify."""

import json

import pytest

from conftest import git
from test_first_run import set_up
from test_plan_approval import move
from test_runs import S, T
from test_runs_gates import ok

PLAN = "Accept new crates at eight, keeping old crates unchanged"
BRIEF = {"objective": PLAN, "criteria": ["Accept eight"], "protected": ["Old crates"],
         "remaining": ["Test threshold"], "next": "Test"}


def record(cli, project, revise=False):
    changes = ({"criteria": ["Reject eight"]} if revise else
               {"remaining": [], "completed": ["Test threshold"], "next": "Review"})
    args = ("--revise",) if revise else ()
    ok(cli(project, "assignment", T, "--record", "--session", S, *args, stdin=json.dumps(BRIEF | changes)))


def approved_build(cli, project, lane=False):
    set_up(cli, project)
    if lane:
        git(project, "switch", "-c", "dev")
        checkout = project.parent / "lane"
        git(project, "worktree", "add", "-q", "-b", f"factory/{T}", str(checkout), "dev")
        project = checkout
    ok(cli(project, "begin", T, "--session", S, "--ask", PLAN, "--lane", "high"))
    ok(cli(project, "assignment", T, "--record", "--session", S, stdin=json.dumps(BRIEF)))
    pending = ok(move(cli, project, "parked", "--question", "Approve?", "--plan", PLAN))
    ok(move(cli, project, "ground", "--approve-plan", pending["plan_request"]["id"]))
    ok(move(cli, project, "plan"))
    ok(move(cli, project, "build", "--detail", PLAN))
    return project


def test_begin_parks_before_resuming_a_changed_build(cli, project):
    approved_build(cli, project)
    record(cli, project, revise=True)
    ok(cli(project, "run", "release", T, "--session", S))
    advice = ok(cli(project, "next", "--session", "relief"))["reason"]
    assert "before editing" in advice and "finish the change" not in advice
    resumed = ok(cli(project, "begin", T, "--session", "relief"))
    assert resumed["approval_required"] and resumed["phase"] == "parked"
    assert not ok(cli(project, "run", "show", T)).get("approved_plan")


@pytest.mark.parametrize("lane", [False, True])
@pytest.mark.parametrize("revise", [False, True])
def test_pass_requires_current_approval_but_progress_can_advance(cli, project, lane, revise):
    work = approved_build(cli, project, lane)
    (work / "crate.py").write_text("def accept(n, old=False):\n    return n > 8 if old else n >= 8\n")
    (work / "test_crate.py").write_text(
        "from crate import accept\n\ndef test_threshold():\n    assert accept(8) and not accept(8, old=True)\n")
    git(work, "add", "crate.py", "test_crate.py")
    git(work, "commit", "-qm", "fix: include new crates at threshold")
    assert ok(cli(work, "verify", T, "--session", S))["verdict"] == "pass"
    record(cli, work, revise)
    ok(cli(work, "run", "release", T, "--session", S))
    resumed = ok(cli(work, "begin", T, "--session", "relief"))
    assert resumed["approval_required"] is revise
    if not revise:
        assert ok(cli(work, "seal", T, "--session", "relief"))["phase"] == "done"
        return
    advice = ok(cli(work, "next", "--session", "relief"))["reason"]
    assert f"factory verify {T}" in advice
    base = git(project, "rev-parse", "HEAD")
    before = ok(cli(work, "run", "show", T))
    commands = [("seal", T), ("run", "advance", T, "report")]
    if lane:
        commands.append(("land", T))
    for command in commands:
        code, data, _ = cli(work, *command, "--session", "relief")
        assert code == 1 and data["error"]["code"] == "unbound_verdict", data
        assert ok(cli(work, "run", "show", T)) == before
    assert git(project, "rev-parse", "HEAD") == base
    result = ok(cli(work, "verify", T, "--session", "relief"))
    assert (result["phase"], result["verdict"], result["evidence"]) == ("parked", None, [])


@pytest.mark.parametrize("phase", ["build", "verify", "integrate"])
def test_stale_approval_overrides_rework_instructions(phase, monkeypatch, tmp_path):
    from conftest import PLUGIN
    from factory_cli import next_step
    from factory_cli.common import Context

    monkeypatch.setattr(next_step.assume, "unheld", lambda run, ctx=None: ["change a threshold"])
    monkeypatch.setattr(next_step.runs, "approved", lambda ctx, run: False)
    run = {"ticket": T, "phase": phase, "branch": "topic", "approved_plan": {"plan": "Original"}}
    for prog in ("factory", "sstack"):
        ctx = Context(tmp_path, PLUGIN, prog=prog)
        instructions = " ".join(next_step._work(ctx, run, S, True))
        assert "revisit the changed scope" in instructions
        assert f"{prog} verify {T}" in instructions
        assert "commit" not in instructions

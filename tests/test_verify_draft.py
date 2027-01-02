"""Verification judges the working tree. Finishing requires the same change in a commit."""

import json

import pytest
from factory_cli import unmerged
from factory_cli.common import Context
from factory_cli.verify_brief import verdict_brief

from conftest import PLUGIN, git
from test_lean import DISCRIMINATING, SESSION, TICKET, begin, setup_committed


def staged_correction(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    files = {"accept-greeting.sh": DISCRIMINATING, "NO_REJECT.md": "Fixed greeting.\n"}
    assert cli(project, "ticket", "draft", TICKET, "--session", SESSION, stdin=json.dumps(files))[0] == 0
    assert cli(project, "freeze", TICKET)[0] == 0
    value = project / "value.txt"
    value.write_text("wrong\n")
    git(project, "add", "value.txt")
    git(project, "commit", "-qm", "first attempt")
    value.write_text("new\n")
    git(project, "add", "value.txt")


def test_a_pass_on_a_draft_cannot_finish_the_wrong_commit(cli, project):
    staged_correction(cli, project)
    value = project / "value.txt"

    def run(command):
        return cli(project, command, TICKET, "--session", SESSION)[1]

    result = run("verify")
    assert (result["verdict"], result["phase"]) == ("pass", "integrate")
    brief = result["brief"]
    assert "working tree" in brief and "uncommitted" in brief
    assert brief.index("commit only authorized ticket edits") < brief.index("factory seal")
    assert "preserve unrelated edits" in brief.lower()
    assert "Only then run factory seal" in brief and "then factory seal" not in brief
    assert git(project, "show", "HEAD:value.txt") == "wrong"
    assert git(project, "show", ":value.txt") == "new"
    assert run("seal")["error"]["code"] == "uncommitted"
    git(project, "restore", "--source=HEAD", "--staged", "--worktree", "value.txt")
    assert run("seal")["error"]["code"] == "patch_changed"
    failed = run("verify")
    assert failed["verdict"] == "fail" and "and commit" not in failed["brief"]
    value.write_text("new\n")
    git(project, "commit", "-qam", "correct greeting")
    passed = run("verify")
    assert passed["verdict"] == "pass" and "uncommitted" not in passed["brief"]
    assert "then factory seal" in passed["brief"]
    assert run("seal")["phase"] == "done"


@pytest.mark.parametrize("commit", [False, True], ids=["discard", "commit"])
def test_begin_inherits_a_verified_draft_only_once_committed(cli, project, commit):
    staged_correction(cli, project)
    base = git(project, "rev-parse", "main")
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["verdict"] == "pass"
    if commit:
        git(project, "commit", "-qm", "correct greeting")
    else:
        git(project, "restore", "--source=HEAD", "--staged", "--worktree", "value.txt")
    tip = git(project, "rev-parse", "HEAD")
    assert cli(project, "run", "release", TICKET, "--session", SESSION)[0] == 0
    code, begun, _ = cli(project, "begin", "t2", "--session", "session-b", "--ask", "Fix the other greeting.")
    assert code == 0, begun
    assert begun["base_sha"] == git(project, "rev-parse", "HEAD") == (tip if commit else base)
    assert begun.get("builds_on", []) == ([{"ticket": TICKET, "branch": "factory/t1"}] if commit else [])
    assert git(project, "rev-parse", "factory/t1") == tip
    ctx = Context(project, PLUGIN)
    assert unmerged.below(ctx, "t2", [TICKET]) == (tip if commit else None)
    assert unmerged.held(ctx, "t2", tip) == begun.get("builds_on", [])


def test_an_unsealed_pass_does_not_cover_later_edits_to_its_branch(cli, project):
    staged_correction(cli, project)
    git(project, "commit", "-qm", "correct greeting")
    passed = git(project, "rev-parse", "HEAD")
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["verdict"] == "pass"
    (project / "value.txt").write_text("new   \n")
    git(project, "commit", "-qam", "unverified spacing")
    assert unmerged.below(Context(project, PLUGIN), "t2", [TICKET]) == passed


def test_a_dirty_pass_keeps_the_review_and_other_steps_before_a_conditional_seal():
    brief = verdict_brief("t1", "s", "pass", {"phase": "integrate"}, [], "advisory", "advisory", uncommitted=True)
    steps = ["factory:reviewer", "required approval", "factory assume", "factory:limits",
             "commit only authorized ticket edits", "until a commit holds the verified patch", "Only then run factory seal"]
    assert "Include new files" in brief
    order = [brief.index(step) for step in steps]
    assert order == sorted(order)


def test_a_job_that_needs_a_commit_can_finish_before_closure():
    run = {"phase": "integrate", "history": [
        {"event": "job", "detail": {"job": "downstream", "state": "started", "exit_code": None}}]}
    brief = verdict_brief("t1", "s", "pass", run, [], uncommitted=True)
    assert brief.index("a commit holds the verified patch") < brief.index("outstanding job") < brief.index("factory seal")


def test_an_unbound_pass_cannot_vouch_for_its_branch_tip(project):
    head = git(project, "rev-parse", "HEAD")
    record = {"ticket": "old", "phase": "integrate", "branch": "main", "base_sha": head,
              "history": [{"event": "verdict", "detail": {"verdict": "pass", "binding": None}}]}
    assert unmerged.work(Context(project, PLUGIN), record) is None


@pytest.mark.parametrize("discard", [True, False])
def test_new_ticket_does_not_credit_a_conflicting_local_branch(cli, project, discard):
    staged_correction(cli, project)
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["verdict"] == "pass"
    if discard:
        git(project, "restore", "--source=HEAD", "--staged", "--worktree", "value.txt")
    else:
        git(project, "commit", "-qm", "correct greeting")
    assert cli(project, "run", "release", TICKET, "--session", SESSION)[0] == 0
    tip = git(project, "rev-parse", "HEAD")
    main = git(project, "rev-parse", "main")
    base, wrong = (main, tip) if discard else (tip, main)
    git(project, "branch", "factory/t2", wrong)
    start = ("begin", "t2", "--session", "session-b", "--ask", "Fix the other greeting.")
    code, result, _ = cli(project, *start)
    assert code == 1 and result["error"]["code"] == "branch_base_mismatch"
    assert "factory/t2" in result["error"]["message"] and base[:12] in result["error"]["message"]
    assert git(project, "branch", "--show-current") == "factory/t1"
    assert git(project, "rev-parse", "factory/t2") == wrong
    assert not (project / ".factory/runs/t2.json").exists()
    code, begun, _ = cli(project, *start, "--branch", "clean-work", "--base-sha", base)
    assert code == 0 and begun["base_sha"] == git(project, "rev-parse", "HEAD") == base
    assert git(project, "rev-parse", "factory/t2") == wrong
    assert bool(begun.get("builds_on")) is not discard


def test_new_ticket_can_use_an_existing_local_branch_on_the_right_commit(cli, project):
    setup_committed(cli, project)
    base = git(project, "rev-parse", "HEAD")
    git(project, "branch", "factory/t2", base)
    code, begun, _ = cli(project, "begin", "t2", "--session", "session-b", "--ask", "Fix the greeting.")
    assert code == 0 and begun["base_sha"] == git(project, "rev-parse", "HEAD") == base
    assert git(project, "branch", "--show-current") == "factory/t2"

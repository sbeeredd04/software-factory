"""factory stop: turn control after the background-task rule (DE1, AUTOPILOT-DESIGN 5)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git
from factory_cli import continuation
from test_lean import ASK, SESSION, TICKET, setup_committed

HOST = "cc-1"
OWNER = {"CLAUDE_CODE_SESSION_ID": HOST}
ALONE = {"FACTORY_UNATTENDED": "1"}
QUESTION = {"last_assistant_message": "Done with step one.\n\nShould I use the new parser?"}
CHOICES = {"last_assistant_message": "Your ask leaves two choices open:\n1. \"1.5\" is refused, not rounded.\n"
                                     "2. An empty string counts as 0.\nStrike what is wrong, then I build."}


def stop(cli, project: Path, event: dict | None = None, env: dict | None = None, host: str = HOST):
    code, data, _ = cli(project, "stop", stdin=json.dumps({"session_id": host, **(event or {})}), env=env)
    assert code == 0, data
    return data


def own(cli, project: Path, *extra: str, host: str = HOST):
    """begin from inside the Claude Code session `host`, so the claim records it."""
    code, data, _ = cli(project, "begin", TICKET, "--session", SESSION, "--ask", ASK, *extra,
                        env={"CLAUDE_CODE_SESSION_ID": host})
    assert code == 0, data
    return data


def override(project: Path, text: str) -> None:
    path = project / ".factory" / "overrides.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + text + "\n", encoding="utf-8")


def test_background_tasks_still_block_first(cli, project):
    data = stop(cli, project, {"background_tasks": [{"id": "bash-1"}]})
    assert data["decision"] == "block"
    assert "Background tasks" in data["reason"]


def test_an_unconfigured_project_allows_the_stop(cli, project):
    assert stop(cli, project, QUESTION) is None


def test_the_claim_records_the_claude_code_session(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    lock = json.loads((project / ".factory" / "runs" / f"{TICKET}.lock").read_text(encoding="utf-8"))
    assert lock["host_session"] == HOST
    cli(project, "run", "claim", TICKET, "--session", SESSION)  # a renewal outside the session keeps it
    lock = json.loads((project / ".factory" / "runs" / f"{TICKET}.lock").read_text(encoding="utf-8"))
    assert lock["host_session"] == HOST


def test_an_owned_build_run_blocks_and_names_the_run(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    data = stop(cli, project)
    assert data["decision"] == "block"
    assert TICKET in data["reason"] and "build" in data["reason"]


def test_another_sessions_live_claim_never_blocks_an_attended_session(cli, project):
    setup_committed(cli, project)
    own(cli, project, host="cc-agent")
    assert stop(cli, project, host="cc-person") is None
    assert stop(cli, project, QUESTION, host="cc-person") is None


def test_a_claim_made_outside_claude_code_holds_no_session(cli, project):
    setup_committed(cli, project)
    assert cli(project, "begin", TICKET, "--session", SESSION, "--ask", ASK)[0] == 0
    assert stop(cli, project) is None


def test_stop_hook_active_without_progress_allows_the_stop(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project)["decision"] == "block"
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_begin_restoring_the_ticket_can_continue_once(cli, project):
    setup_committed(cli, project)
    branch = f"factory/{TICKET}"
    git(project, "switch", "-qc", branch)
    head = git(project, "rev-parse", "HEAD")
    worker = (TICKET, "--session", SESSION)
    assert cli(project, "run", "create", TICKET, "--branch", branch, "--base-sha", head)[0] == 0
    assert cli(project, "run", "claim", *worker, env=OWNER)[0] == 0
    for phase in ("plan", "build"):
        assert cli(project, "run", "advance", *worker, phase, env=OWNER)[0] == 0
    assert stop(cli, project)["decision"] == "block"
    restored = own(cli, project, "--lane", "fast")
    assert restored["created_ticket"] and not restored["created_run"]
    assert git(project, "rev-parse", "HEAD") == head
    assert stop(cli, project, {"stop_hook_active": True})["decision"] == "block"
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_repeating_begin_or_claim_is_idle_until_the_checkout_changes(cli, project):
    from test_preflight import ready

    ready(project, cli)
    assert cli(project, "preflight")[1]["ok"]
    begin = ("begin", TICKET, "--session", SESSION)
    claim = ("run", "claim", TICKET, "--session", SESSION)
    env = {**OWNER, **ALONE}
    again = {"stop_hook_active": True}
    assert cli(project, *begin, "--ask", ASK, env=env)[0] == 0
    assert stop(cli, project, env=env)["decision"] == "block"
    for minute, action in enumerate((begin, claim, begin), 1):
        env["FACTORY_NOW"] = f"2026-01-01T00:{minute:02d}:00Z"
        assert cli(project, *action, env=env)[0] == 0
        assert stop(cli, project, again, env) is None
    record = json.loads((project / ".factory/runs" / f"{TICKET}.json").read_text())
    assert sum(e["event"] == "renewed" for e in record["history"]) == 3
    assert record["claim"]["lease_until"] == "2026-01-01T01:03:00Z"

    assert cli(project, *claim, "--lease-minutes", "1", env=env)[0] == 0
    assert stop(cli, project, again, env)["decision"] == "block"
    assert stop(cli, project, again, env) is None

    git(project, "switch", "-qc", "standby")
    assert stop(cli, project, env=env)["decision"] == "block"
    assert cli(project, *begin, env=env)[0] == 0  # returns to the run branch at the same commit
    assert stop(cli, project, again, env)["decision"] == "block"
    assert stop(cli, project, again, env) is None


def test_renewal_keeps_changes_of_authority_checkout_and_owner_visible(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    env = {**OWNER, **ALONE}
    claim = ("run", "claim", TICKET, "--session", SESSION)
    again = {"stop_hook_active": True}
    assert stop(cli, project, env=env)["decision"] == "block"
    assert cli(project, *claim, env=env)[1]["claim"]["unattended"]
    assert stop(cli, project, again, env)["decision"] == "block"

    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    again["cwd"] = str(lane)
    assert cli(lane, *claim, env=env)[0] == 0
    assert stop(cli, project, again, env)["decision"] == "block"
    other = {**env, "CLAUDE_CODE_SESSION_ID": "other"}
    # A handoff and return between Stops leave the original owner on the live claim.
    assert cli(lane, *claim, env=other)[0] == 0
    assert cli(lane, *claim, env=env)[0] == 0
    assert stop(cli, project, again, env)["decision"] == "block"
    assert stop(cli, project, again, env) is None
    assert cli(lane, *claim, env=other)[1]["claim"]["host_session"] == "other"
    assert stop(cli, project, again, env)["decision"] == "block"
    assert stop(cli, project, again, env) is None
    env["FACTORY_NOW"] = "2026-01-01T02:00:00Z"
    assert cli(project, *claim, env=env)[1]["taken_over"]
    assert stop(cli, project, again, env)["decision"] == "block"


def test_stop_hook_active_after_progress_blocks_again(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project)["decision"] == "block"
    (project / "work.txt").write_text("progress\n", encoding="utf-8")
    assert stop(cli, project, {"stop_hook_active": True})["decision"] == "block"


def test_every_chained_block_needs_fresh_progress(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    for n in range(10):  # past the platform cap of 8: each block follows progress, so none is spent idle
        (project / "work.txt").write_text(f"{n}\n", encoding="utf-8")
        assert stop(cli, project, {"stop_hook_active": n > 0}) is not None
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_progress_in_the_owned_lane_counts_and_elsewhere_does_not(cli, project):
    setup_committed(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    code, _data, _ = cli(lane, "begin", TICKET, "--session", SESSION, "--ask", ASK, env=OWNER)
    assert code == 0
    assert stop(cli, project)["decision"] == "block"
    (lane / "edit.txt").write_text("lane work\n", encoding="utf-8")
    assert stop(cli, project, {"stop_hook_active": True})["decision"] == "block"
    (project / "someone-else.txt").write_text("not this session's work\n", encoding="utf-8")
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_an_attended_question_before_the_first_edit_waits_for_the_answer(cli, project):
    """The start skill tells the agent to ask once and wait; the hook must not answer for the director."""
    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project, QUESTION) is None
    assert stop(cli, project, {"last_assistant_message": "I will start now."})["decision"] == "block"  # nothing to wait for


def test_an_attended_list_of_choices_before_the_first_edit_waits_for_the_answer(cli, project):
    """The start line asks for exactly this turn: list the choices, "numbered, and wait: the user strikes what is wrong"."""
    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project, CHOICES) is None
    (project / "work.txt").write_text("begun\n", encoding="utf-8")
    assert stop(cli, project, CHOICES)["decision"] == "block"


@pytest.mark.parametrize("message", [
    "**1.** round\n**2.** refuse", "Open:\n\n  1) round", "| # | choice |\n|---|---|\n| 1 | round |", "(1) round", "1、四捨五入"])
def test_a_numbered_list_is_known_however_it_is_written(message: str):
    assert continuation.waits(message)


@pytest.mark.parametrize("message", [
    "I will start now.", "1.5 is refused.", "3 files changed.", "100% of the tests pass.", "2026-01-31 is the last day.", "", None])
def test_a_line_with_a_number_in_front_is_no_list(message: str | None):
    assert not continuation.waits(message)


@pytest.mark.parametrize("message", [
    "sub は a - b を返しますか？", "「a - b ですか？」", "هل ترجع a - b؟", "Say so.\n\n**Shall I (or not?)**", "Really?!"])
def test_a_question_is_known_in_any_script(message: str):
    assert continuation.ends_on_question(message)


@pytest.mark.parametrize("after", [
    " (yes/no)", " **[y/N]**", "\n(yes/no)", " _(I would say no.)_", "（はい/いいえ）", "\n\n---", "\n\n***\n", " (yes/no) [docs](http://x.y)\n\n---"])
def test_brackets_and_a_rule_line_after_a_question_leave_it_the_last_thing_said(after: str):
    assert continuation.ends_on_question(f"Should None count as 0?{after}")


@pytest.mark.parametrize("message", [
    "Does it work? Yes, it does.", "It works (yes/no was asked).", "Why? I fixed it (see a.py).", "(done)", "---", "", None])
def test_a_question_that_was_answered_since_is_not_the_last_thing_said(message: str | None):
    assert not continuation.ends_on_question(message)


def test_an_unattended_report_with_a_list_is_no_question(cli, project):
    """seal's text for the director is a numbered list; the session that says it is done must be able to end."""
    setup_committed(cli, project)
    assert stop(cli, project, CHOICES, env=ALONE) is None
    assert "factory assume" in stop(cli, project, {"last_assistant_message": "a - b ですか？"}, env=ALONE)["reason"]


def test_an_attended_question_after_an_edit_does_not_end_the_turn(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    (project / "work.txt").write_text("begun\n", encoding="utf-8")
    data = stop(cli, project, QUESTION)
    assert "factory assume" not in data["reason"]  # the owned build run still holds the turn
    assert stop(cli, project, QUESTION, host="cc-person") is None


def test_a_commit_counts_as_an_edit_and_kernel_files_do_not(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    (project / ".factory" / "tickets" / TICKET / "notes.md").write_text("n\n", encoding="utf-8")
    assert stop(cli, project, QUESTION) is None
    (project / "work.txt").write_text("begun\n", encoding="utf-8")
    git(project, "add", "work.txt")
    git(project, "commit", "-q", "-m", "feat: begun")
    assert stop(cli, project, QUESTION)["decision"] == "block"


def test_files_that_differed_before_the_run_began_are_not_its_edits(cli, project):
    """A person asks for work with notes and half an edit of their own in the tree: the run has still changed nothing."""
    setup_committed(cli, project)
    (project / "README.md").write_text("half an edit\n", encoding="utf-8")
    (project / "notes.txt").write_text("mine\n", encoding="utf-8")
    own(cli, project)
    assert stop(cli, project, QUESTION) is None
    assert stop(cli, project)["decision"] == "block"  # nothing asked, so the open run still holds the turn
    git(project, "stash", "-q", "-u")
    assert stop(cli, project, QUESTION) is None  # the person put their own work away: nothing differs at all


LEFT_BY_TESTS = ("__pycache__/calc.cpython-311.pyc", "tests/__pycache__/x.pyc", ".pytest_cache/v/ids", ".coverage", "coverage.xml",
                 "web/node_modules/a/index.js", "junit.xml")


@pytest.mark.parametrize("before", [(), LEFT_BY_TESTS[:3]])
def test_what_a_test_run_leaves_is_not_the_first_edit(cli, project, before: tuple):
    """An agent that looks before it asks runs the tests, and not every project has a .gitignore."""
    setup_committed(cli, project)

    def leave(names: tuple, text: str) -> None:
        for name in names:
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(text, encoding="utf-8")

    leave(before, "from before\n")
    own(cli, project)
    leave(LEFT_BY_TESTS, "from this run\n")
    assert stop(cli, project, QUESTION) is None
    (project / "tests").mkdir(exist_ok=True)
    (project / "tests" / "coverage.py").write_text("x = 1\n", encoding="utf-8")
    assert stop(cli, project, QUESTION)["decision"] == "block"


@pytest.mark.parametrize("edit", ["changed", "removed"])
def test_a_run_that_touches_a_file_from_before_has_begun(cli, project, edit: str):
    setup_committed(cli, project)
    for name in ("notes.txt", "todo.txt"):
        (project / name).write_text("mine\n", encoding="utf-8")
    own(cli, project)
    if edit == "changed":
        (project / "notes.txt").write_text("mine, and the run's\n", encoding="utf-8")
    else:
        (project / "notes.txt").unlink()
    own(cli, project)  # begin again takes no new picture of the tree
    assert stop(cli, project, QUESTION)["decision"] == "block"


def test_a_question_in_a_lane_waits_until_the_lane_changes(cli, project):
    setup_committed(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    assert cli(lane, "begin", TICKET, "--session", SESSION, "--ask", ASK, env=OWNER)[0] == 0
    (project / "someone-else.txt").write_text("not this run's\n", encoding="utf-8")
    assert stop(cli, project, QUESTION) is None
    (lane / "edit.txt").write_text("lane work\n", encoding="utf-8")
    assert stop(cli, project, QUESTION)["decision"] == "block"


def test_an_unattended_question_ending_at_low_tier_blocks_with_an_assumption(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    data = stop(cli, project, QUESTION, env=ALONE)
    assert data["decision"] == "block"
    assert "factory assume" in data["reason"]


def test_the_unattended_question_reason_names_the_one_park_rule(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    reason = stop(cli, project, QUESTION, env=ALONE)["reason"]
    assert "a high-tier run or a principle conflict" in reason and "narrowest reading" in reason


def test_an_unattended_question_ending_at_high_tier_allows_the_stop(cli, project):
    setup_committed(cli, project)
    assert own(cli, project, "--lane", "high")["phase"] == "plan"
    assert stop(cli, project, QUESTION, env=ALONE) is None


def test_the_flag_off_turns_question_blocking_off(cli, project):
    setup_committed(cli, project)
    override(project, "[autopilot]\nblock_questions = false")
    own(cli, project)
    data = stop(cli, project, QUESTION, env=ALONE)
    assert "factory assume" not in data["reason"]  # the build rule still holds


def test_the_flag_off_keeps_the_build_rule_at_high_tier(cli, project):
    setup_committed(cli, project)
    override(project, "[autopilot]\nblock_questions = false")
    own(cli, project, "--lane", "high")
    path = project / ".factory" / "runs" / f"{TICKET}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**record, "phase": "build"}), encoding="utf-8")  # as if the plan was approved
    data = stop(cli, project, QUESTION, env=ALONE)
    assert data is not None and "build" in data["reason"], data


def test_assume_records_the_assumption_on_the_run(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, "--text", "Use the new parser.")
    assert code == 0, data
    assert data["assumptions"] == ["Use the new parser."]
    code, refused, _ = cli(project, "assume", TICKET, "--session", "other", "--text", "x")
    assert code == 1, refused


def test_unattended_with_a_workable_backlog_ticket_blocks(cli, project):
    setup_committed(cli, project)
    (project / "backlog").mkdir()
    (project / "backlog" / "b1.md").write_text("---\nid: b1\ntitle: Fix the date parser\n---\nIt drops the year.\n",
                                               encoding="utf-8")
    data = stop(cli, project, env=ALONE)
    assert data["decision"] == "block" and "b1" in data["reason"]
    assert stop(cli, project) is None  # attended: open backlog does not hold the turn


def test_a_broken_state_file_allows_the_stop(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    cache = project / ".factory" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "stop.json").write_text("{not json", encoding="utf-8")
    assert stop(cli, project) is None


def test_a_new_session_id_inside_the_claimed_lane_still_owns_the_run(cli, project):
    setup_committed(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    assert cli(lane, "begin", TICKET, "--session", SESSION, "--ask", ASK, env=OWNER)[0] == 0
    lock = json.loads((project / ".factory" / "runs" / f"{TICKET}.lock").read_text(encoding="utf-8"))
    assert Path(lock["worktree"]).resolve() == lane.resolve()
    after_clear = {"cwd": str(lane / "sub")}
    assert stop(cli, project, after_clear, host="cc-after-clear")["decision"] == "block"
    assert stop(cli, project, {"cwd": str(project)}, host="cc-after-clear") is None


def test_the_main_checkout_never_makes_a_session_an_owner(cli, project):
    setup_committed(cli, project)
    own(cli, project, host="cc-agent")
    assert stop(cli, project, {"cwd": str(project)}, host="cc-person") is None


def test_the_stop_hooks_own_state_write_is_not_progress(cli, project):
    setup_committed(cli, project)
    (project / ".factory" / ".gitignore").write_text("runs/*.lock\n", encoding="utf-8")  # cache/ not ignored
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "older ignore file")
    own(cli, project)
    assert stop(cli, project)["decision"] == "block"
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_ownership_reads_worktrees_once_per_observation(cli, project, tmp_path, monkeypatch):
    from unittest.mock import call, patch

    from factory_cli import common

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    base = git(project, "rev-parse", "HEAD")
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "orders", str(lane), base)
    for branch, checkout in (("main", project), ("orders", lane)):
        assert cli(project, "run", "create", branch, "--branch", branch, "--base-sha", base)[0] == 0
        assert cli(checkout, "run", "claim", branch, "--session", branch, env=OWNER)[0] == 0

    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")  # Match the claims created by the CLI fixture.
    ctx = common.Context(project, project)
    for cwd, expected in ((project, []), (lane, ["orders"]), (None, [])):
        with patch.object(common, "_git_out", wraps=common._git_out) as git_out:
            found = continuation.owned(ctx, "new-host", str(cwd) if cwd else None)
        assert [row["ticket"] for row in found] == expected
        assert git_out.call_args_list.count(call(project, "worktree", "list", "--porcelain")) == int(cwd is not None)


@pytest.mark.parametrize("skip", ["secret", "in_progress"])
def test_stop_ignores_its_own_checkpoint_skips_but_keeps_the_history(cli, project, skip):
    setup_committed(cli, project)
    own(cli, project)
    env = {**OWNER, **ALONE}
    event = {"cwd": str(project), "stop_hook_active": True}
    draft = project / "README.md"
    if skip == "secret":
        (project / ".env").write_text("sample\n")
        git(project, "add", ".env")
    else:
        assert cli(project, "focus", "--ticket", TICKET, "--session", SESSION, env=env)[0] == 0
        git(project, "switch", "-qc", "incoming")
        (project / "incoming.txt").write_text("incoming\n")
        git(project, "add", "incoming.txt")
        git(project, "commit", "-qm", "incoming")
        git(project, "switch", "-q", f"factory/{TICKET}")
        git(project, "merge", "--no-ff", "--no-commit", "incoming")
        draft.write_text("draft one\n")

    head = git(project, "rev-parse", "HEAD")
    assert stop(cli, project, {"cwd": str(project)}, env)["decision"] == "block"
    assert stop(cli, project, event, env) is None
    job = ("run", "job", TICKET, "--session", SESSION, "--job", "build", "--state")
    for action in [("started",), ("finished", "--exit-code", "0")]:
        assert cli(project, *job, *action, env=env)[0] == 0
        assert stop(cli, project, event, env)["decision"] == "block"
        assert stop(cli, project, event, env) is None

    draft.write_text("draft two\n")
    assert stop(cli, project, event, env)["decision"] == "block"
    assert stop(cli, project, event, env) is None
    record = json.loads((project / ".factory/runs" / f"{TICKET}.json").read_text())
    assert sum(e["event"] == f"checkpoint_skipped_{skip}" for e in record["history"]) == 8
    if skip == "secret":
        assert git(project, "show", "HEAD:README.md") == "draft two"
        assert git(project, "ls-files", ".env") == "" and (project / ".env").read_text() == "sample\n"
    else:
        assert git(project, "rev-parse", "HEAD") == head
        assert git(project, "rev-parse", "MERGE_HEAD") == git(project, "rev-parse", "incoming")


def test_stop_reports_partial_staging_without_reopening_the_same_turn(cli, project):
    setup_committed(cli, project)
    own(cli, project)
    draft = project / "README.md"
    draft.write_text("first version\n")
    git(project, "add", draft.name)
    draft.write_text("second version\n")
    (project / ".env").write_text("sample\n")
    git(project, "add", ".env")
    head = git(project, "rev-parse", "HEAD")

    data = stop(cli, project, env={**ALONE, **OWNER})
    assert data["decision"] == "block" and "build" in data["reason"]
    assert "checkpoint" in data["reason"].lower() and "staged" in data["reason"]
    assert stop(cli, project, {"stop_hook_active": True}, env={**ALONE, **OWNER}) is None
    assert git(project, "show", ":README.md") == "first version"
    assert git(project, "show", ":.env") == "sample"
    assert draft.read_text() == "second version\n"
    assert git(project, "rev-parse", "HEAD") == head

    git(project, "add", draft.name)
    stop(cli, project, env={**ALONE, "CLAUDE_CODE_SESSION_ID": "another-session"}, host="another-session")
    assert git(project, "rev-parse", "HEAD") == head
    assert git(project, "show", ":README.md") == "second version"
    resumed = stop(cli, project, {"stop_hook_active": True}, env={**ALONE, **OWNER})
    assert resumed["decision"] == "block" and "checkpoint" not in resumed["reason"].lower()
    assert git(project, "show", "HEAD:README.md") == "second version"
    assert ".env" not in git(project, "ls-tree", "--name-only", "HEAD").splitlines()
    assert (project / ".env").read_text() == "sample\n"


@pytest.mark.parametrize("diagnostic", ["echo private-diagnostic >&2", ""])
def test_stop_reports_a_failed_checkpoint_without_quoting_the_hook(cli, project, diagnostic):
    setup_committed(cli, project)
    own(cli, project)
    (project / "README.md").write_text("draft\n")
    hook = project / ".git/hooks/pre-commit"
    hook.write_text(f"#!/bin/sh\n{diagnostic}\nexit 1\n")
    hook.chmod(0o755)
    head = git(project, "rev-parse", "HEAD")

    data = stop(cli, project, {"background_tasks": True}, env={**ALONE, **OWNER})
    assert data["decision"] == "block" and "Background tasks" in data["reason"]
    assert "checkpoint" in data["reason"].lower() and TICKET in data["reason"]
    assert "private-diagnostic" not in data["reason"]
    assert git(project, "rev-parse", "HEAD") == head


def test_checkpoint_error_keeps_the_spending_limit(project, monkeypatch, capsys):
    from conftest import PLUGIN
    from factory_cli import stop as stop_command
    from factory_cli.common import Context, FactoryError

    def unavailable(ctx, event):
        raise FactoryError("no_session", "private diagnostic")

    monkeypatch.setattr(stop_command, "event_text", lambda: '{"background_tasks": true}')
    monkeypatch.setattr(stop_command.fuel, "at_stop", lambda ctx, event: True)
    monkeypatch.setattr(stop_command.resume, "at_hook", unavailable)
    assert stop_command._handle(None, Context(project, PLUGIN)) is None
    err = capsys.readouterr().err.lower()
    assert "checkpoint" in err and "fuel" not in err and "private" not in err

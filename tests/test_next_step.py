"""The command that comes next for a run (next_step.py): the resume note, strike, next and the Stop hook name the same one,
and the kernel takes it, as it is written, from the session it is told to.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
from pathlib import Path

import pytest

from conftest import git
from test_assumed import ONE
from test_authority import UNATTENDED
from test_branch_state import HOST, fast_lane
from test_land import finish, integration, record, start
from test_strike import decided, strike

VERIFY = ("verify", "t1", "--session", "h1", "--timeout", "30")


def note(cli, where: Path, host: str = "h1") -> str:
    event = {"session_id": host, "cwd": str(where), "hook_event_name": "SessionStart", "source": "resume"}
    said = cli(where, "status", "--hook", stdin=json.dumps(event), env={"CLAUDE_CODE_SESSION_ID": host})[1]
    return said["hookSpecificOutput"]["additionalContext"]


def stop(cli, where: Path, host: str = "h1", message: str = "", env: dict | None = None) -> str:
    event = {"session_id": host, "cwd": str(where), "last_assistant_message": message}
    return (cli(where, "stop", stdin=json.dumps(event), env={"CLAUDE_CODE_SESSION_ID": host, **(env or {})})[1] or {}).get("reason", "")


def after(said: str) -> str:
    return re.split(r"(?:next|still open): ", said, maxsplit=1)[1].split(". This session's id")[0]


def commands(step: str) -> list[list[str]]:
    """The run, begin, verify, seal and land commands a step names, in their order, without a full stop that ends it."""
    return [shlex.split(found)[1:] for found in re.findall(r"factory (?:run|begin|verify|seal|land) [^,]*?(?=,|\.?$|\.? Or )", step)]


def verified(cli, project: Path) -> None:
    decided(cli, project, ONE, seal=False)
    assert cli(project, *VERIFY, env=HOST)[1]["phase"] == "integrate"


def test_while_a_struck_line_waits_every_place_names_verify_and_none_names_seal(cli, project: Path):
    verified(cli, project)
    said = [strike(project, 1)[1]["next_step"], note(cli, project), stop(cli, project),
            cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]]
    steps = [after(text) for text in said]
    assert all(commands(step) == [["verify", "t1", "--session", "h1"]] for step in steps), steps
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    assert commands(after(note(cli, project))) == [["seal", "t1", "--session", "h1"]]
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["phase"] == "done"


def test_a_line_struck_at_merge_ready_is_claimed_first_and_next_offers_the_rework(cli, project: Path):
    """land released the claim, and next said that the run waits for the director's merge, which the kernel refuses now."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assert cli(lane, "assume", "t1", "--session", "t1", "--text", ONE)[0] == 0
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    alone = {**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "loop"}
    assert cli(lane, "land", "t1", "--session", "t1", env={**alone, "CLAUDE_CODE_SESSION_ID": "t1"})[1]["merge_ready"]
    assert cli(lane, "next", "--session", "loop", env=alone)[1]["ticket"] is None
    step = strike(lane, 1)[1]["next_step"]
    assert commands(step) == [["run", "claim", "t1", "--session", "h1"], ["verify", "t1", "--session", "h1"]], step
    assert cli(lane, "next", "--session", "loop", env=alone)[1]["ticket"] == "t1"
    for words in commands(step):
        code, data, _ = cli(lane, *words)
        assert code == 0, data
    assert data["verdict"] == "pass"


def test_a_line_struck_while_another_session_works_names_no_command_that_is_refused(cli, project: Path):
    verified(cli, project)
    step = strike(project, 1, env={"CLAUDE_CODE_SESSION_ID": "director"})[1]["next_step"]
    assert "another session holds it until" in step and "factory verify" not in step, step


@pytest.mark.parametrize("env", [{}, UNATTENDED], ids=["attended", "unattended"])
def test_the_stop_hook_offers_factory_ask_only_where_the_kernel_takes_it(cli, project: Path, env: dict):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    ask = ("ask", "--ticket", "t1", "--session", "h1", "--action", "a", "--cost", "none", "--risk", "none", "--default", "d", "--yes-no", "y?")
    assert "factory ask --ticket t1 --session h1" in stop(cli, project, env=env)
    assert cli(project, "run", "advance", "t1", "verify", "--session", "h1", env=HOST)[0] == 0
    for message in ("", "Shall I go on?"):
        assert "factory ask" not in stop(cli, project, message=message, env=env)
    assert commands(after(stop(cli, project))) == [["verify", "t1", "--session", "h1"]]
    assert cli(project, *ask, env=HOST)[1]["error"]["code"] == "verdict_required"


def test_every_place_names_the_name_the_claim_was_made_under(cli, project: Path):
    """The start line said to pass the session's id to every command, and the kernel refused it for the run it had just named."""
    integration(cli, project)
    assert cli(project, "begin", "t1", "--session", "my label", "--ask", "Do t1.", env=HOST)[0] == 0
    said = note(cli, project)
    assert "pass --session h1 to every factory command, but --session 'my label' for run t1." in said
    assert "factory verify t1 --session 'my label'" in said and "factory verify t1 --session 'my label'" in stop(cli, project)
    assert "factory assume t1 --session 'my label'" in stop(cli, project, message="Shall I?", env=UNATTENDED)
    refused = cli(project, "assume", "t1", "--session", "h1", "--text", "x", env=HOST)[1]["error"]
    assert refused["code"] == "claimed_by_other" and "--session 'my label'" in refused["message"]
    assert cli(project, "assume", "t1", "--session", "my label", "--text", "x", env=HOST)[0] == 0


@pytest.mark.parametrize("label", ["--ticket", "worker's <session>"])
def test_recovery_renders_the_claim_label_once(cli, project, label):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "t1", f"--session={label}", "--lane", "fast", "--ask", "Do t1.", env=HOST)[0] == 0
    git(project, "switch", "-q", "main")
    event = json.dumps({"session_id": HOST["CLAUDE_CODE_SESSION_ID"]})
    compact = cli(project, "checkpoint", "--hook", stdin=event, env=HOST)[1]["resume"]
    choice = cli(project, "next", "--ticket", "t1", f"--session={label}", env=HOST)[1]
    steps = [commands(after(text)) for text in (note(cli, project), compact, stop(cli, project), choice["reason"])]
    assert all(step == steps[0] for step in steps), steps
    begin, verify = steps[0]
    assert begin[:2] == ["begin", "t1"] and verify == ["verify", "t1", *begin[2:]]
    code, resumed, _ = cli(project, *begin, env=HOST)
    assert code == 0 and resumed["session"] == label, resumed


def test_after_an_edit_the_note_names_verify_and_before_the_commit_no_bare_seal(cli, project: Path):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    (project / "test_value.py").write_text("assert open('value.txt').read() == 'new\\n'\n", encoding="utf-8")
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    step = after(note(cli, project))
    assert step.startswith("commit only authorized ticket edits")
    assert commands(step) == [["seal", "t1", "--session", "h1"]]
    (project / "value.txt").write_text("newer\n", encoding="utf-8")
    step = after(note(cli, project))
    assert "commit" not in step and "preserve unrelated edits" in step
    assert "clean checkout" in step and step.count("verify") == 1
    assert commands(step) == [["verify", "t1", "--session", "h1"]]
    head = git(project, "rev-parse", "HEAD")
    result = cli(project, *commands(step)[0], env=HOST)[1]
    assert result["verdict"] == "fail"
    assert git(project, "rev-parse", "HEAD") == head


@pytest.mark.parametrize("failure", ["comparison", "inventory"])
def test_unreadable_coverage_keeps_work_until_the_next_successful_read(cli, project: Path, monkeypatch, failure):
    from conftest import PLUGIN
    from factory_cli import binding, next_step, runs, untracked
    from factory_cli.common import Context, FactoryError

    verified(cli, project)
    ctx = Context(project, PLUGIN)
    record = runs.load(ctx, "t1")
    head = git(project, "rev-parse", "HEAD")
    draft = project / "another.txt"
    draft.write_text("pending\n", encoding="utf-8")

    def unreadable(*args, **kwargs):
        if failure == "inventory":
            raise subprocess.CalledProcessError(128, ["git", "-C", "private", "ls-files"])
        raise FactoryError("git_failed", "private read failure")

    with monkeypatch.context() as patch:
        if failure == "inventory":
            patch.setattr(untracked, "_listed", unreadable)
        else:
            patch.setattr(binding, "bind", unreadable)
        step = next_step.step(ctx, record, "h1", "h1")
        assert "factory next --ticket t1 --session h1" in step and "preserve" in step.lower()
        assert not commands(step) and "commit" not in step and "private" not in step
    assert commands(next_step.step(ctx, record, "h1", "h1")) == [["verify", "t1", "--session", "h1"]]
    assert git(project, "rev-parse", "HEAD") == head and draft.read_text(encoding="utf-8") == "pending\n"
    assert runs.load(ctx, "t1") == record


def test_a_run_whose_branch_is_not_checked_out_is_begun_again_first(cli, project: Path):
    """verify is refused on another branch; begin finds the run's own, here or in the lane that has it."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    step = after(note(cli, project))
    assert commands(step)[0] == ["begin", "t1", "--session", "h1"], step
    assert cli(project, *commands(step)[0], env=HOST)[1]["branch"] == "factory/t1"
    git(project, "switch", "-q", "dev")
    lane = project.parent / "a lane"
    git(project, "worktree", "add", "-q", str(lane), "factory/t1")
    assert f"next: cd {shlex.quote(str(lane.resolve()))} && factory begin t1 --session h1" in note(cli, project)


def test_a_checkpoints_note_names_no_folder_of_this_machine(cli, project: Path):
    """It goes into a commit message."""
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    event = {"session_id": "t1", "cwd": str(lane), "hook_event_name": "PreCompact"}
    code, data, _ = cli(project, "checkpoint", "--hook", stdin=json.dumps(event), env={**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "t1"})
    assert code == 0 and data["checkpoints"][0]["committed"], data
    said = git(lane, "log", "-1", "--format=%B")
    assert "Factory-Resume: Resume run t1" in said and str(project.parent) not in said, said
    assert record(project, "t1")["phase"] in said


def test_unreadable_feature_history_preserves_a_verified_draft(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import feature_select, next_step, verify_run
    from factory_cli.common import Context, FactoryError
    from test_features import add
    from test_verify_draft import SESSION, TICKET, staged_correction

    add(cli, project, "greet", "--file", "value.txt", "--status", "verified", "--test", "grep -qx new value.txt")
    git(project, "add", "-f", ".factory/features.json")
    staged_correction(cli, project)
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["verdict"] == "pass"
    ctx = Context(project, PLUGIN)
    before = record(project, TICKET)
    retry = ["next", "--ticket", TICKET, "--session", SESSION]

    def unreadable(*args):
        raise FactoryError("git_failed", "private map read error")

    with monkeypatch.context() as patch:
        patch.setattr(feature_select, "_prior_owners", unreadable)
        step = next_step.step(ctx, before, SESSION, SESSION)
        assert shlex.join(["factory", *retry]) in step and "preserve" in step.lower()
        assert not commands(step) and "commit" not in step and "private" not in step
        with pytest.raises(FactoryError) as refused:
            verify_run._again(ctx, TICKET, SESSION, before)
        assert refused.value.code == "git_failed" and "private" not in refused.value.message

    code, advice, _ = cli(project, *retry)
    assert code == 0 and "commit only authorized ticket edits" in advice["reason"]
    assert record(project, TICKET) == before
    assert git(project, "show", "HEAD:value.txt") == "wrong"
    assert git(project, "show", ":value.txt") == "new"


def test_unreadable_feature_history_allows_only_an_existing_merge_receipt(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import feature_select, next_step
    from factory_cli.common import Context, FactoryError
    from test_features import add
    from test_landing_recovery import begin_lane

    add(cli, project, "price", "--file", "price.txt", "--status", "verified", "--test", "grep -qx new price.txt")
    integration(cli, project)
    lane = begin_lane(cli, project, "price")
    finish(cli, lane, "price", {"price.txt": "new"})
    ctx = Context(lane, PLUGIN, project)
    before = record(project, "price")

    def unreadable(*args):
        raise FactoryError("git_failed", "private map read error")

    monkeypatch.setattr(feature_select, "_prior_owners", unreadable)
    assert not commands(next_step.step(ctx, before, "price", "price"))
    git(project, "merge", "--no-ff", "--no-edit", "factory/price")
    assert commands(next_step.step(ctx, before, "price", "price")) == [["land", "price", "--session", "price"]]
    (lane / "price.txt").write_text("different")
    assert not commands(next_step.step(ctx, before, "price", "price"))
    assert record(project, "price") == before


@pytest.mark.parametrize("state", [
    "corrected", "pending", "rechecked", "loose", "staged", "note", "conflicting", "duplicate",
])
def test_next_checks_the_answer_on_the_branch_begin_will_restore(cli, project, state):
    from conftest import RED

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    append = ("intent", "append", "--type", "decision", "--text")
    old = cli(project, *append, "t1: Include reserved stock")[1]["id"]
    if state == "rechecked":
        git(project, "add", ".factory/intent")
        git(project, "commit", "-qm", "Record earlier answer")
    assert cli(project, "begin", "t1", "--session", "h1", "--ask", "Fix stock totals", "--lane", "fast")[0] == 0
    files = {"accept-stock.sh": RED, "NO_REJECT.md": "No invalid cases.\n"}
    assert cli(project, "ticket", "draft", "t1", "--session", "h1", stdin=json.dumps(files))[0] == 0
    assert cli(project, "freeze", "t1")[0] == 0
    (project / "built.txt").write_text("8\n")
    git(project, "add", "built.txt", ".factory/tickets", ".factory/intent")
    git(project, "commit", "-qm", "Fix stock totals")
    assert cli(project, *VERIFY)[1]["verdict"] == "pass"
    proposal = ["--pending"] if state == "pending" else []
    if state == "note":
        append = ("intent", "append", "--type", "note", "--text")
    assert cli(project, *append, "Exclude reserved stock", "--supersedes", old, *proposal)[0] == 0
    if state in ("conflicting", "duplicate"):
        other = "Exclude reserved stock" if state == "duplicate" else "Count all stock"
        assert cli(project, *append, other, "--supersedes", old)[0] == 0
    if state == "rechecked":
        (project / "built.txt").write_text("5\n")
        assert cli(project, *VERIFY)[1]["verdict"] == "pass"
    git(project, "add", ".factory/intent", "built.txt")
    git(project, "commit", "-qm", "Record stock decision")
    assert cli(project, "run", "release", "t1", "--session", "h1")[0] == 0
    git(project, "switch", "-q", "main")
    if state in ("loose", "staged"):
        assert cli(project, *append, "Keep the unrelated report")[0] == 0
        if state == "staged":
            git(project, "add", ".factory/intent")
    query = ("next", "--ticket", "t1", "--session", "relief")
    reason = cli(project, *query)[1]["reason"]
    assert "reserved stock" not in reason and git(project, "branch", "--show-current") == "main"
    assert "factory begin t1 --session relief" in reason
    if state == "pending":
        assert "factory seal t1 --session relief" in reason and "verify" not in reason
    elif state in ("corrected", "duplicate"):
        assert "intent show" in reason and "factory verify t1 --session relief" in reason
        assert "seal" not in reason and "factory next" not in reason
    else:
        assert "intent show" in reason and "factory next --ticket t1 --session relief" in reason
        assert "seal" not in reason and "verify" not in reason
    if state == "staged":
        staged = git(project, "ls-files", "-s", ".factory/intent")
        assert cli(project, "begin", "t1", "--session", "relief")[0] == 1
        assert git(project, "ls-files", "-s", ".factory/intent") == staged
        assert git(project, "branch", "--show-current") == "main"
        return
    resumed = cli(project, "begin", "t1", "--session", "relief", "--context")[1]
    assert resumed["branch"] == "factory/t1" and resumed["phase"] == "integrate"
    if state in ("pending", "rechecked"):
        assert "next_step" not in resumed
    else:
        assert "factory intent show" in resumed["next_step"] and "conflicting" in resumed["next_step"]
        assert "factory verify t1 --session relief" in resumed["next_step"]
    after_switch = cli(project, *query)[1]["reason"]
    assert ("factory seal" if state in ("pending", "rechecked") else "factory verify") in after_switch


@pytest.mark.parametrize("fields", [
    {"supersedes": "I1"}, {"supersedes": [1]}, {"status": "possibly"},
    {"text": 42, "revokes": "a" * 64},
])
def test_switch_preview_declines_unreadable_decision_shapes(monkeypatch, project, fields):
    from conftest import PLUGIN
    from factory_cli import intent
    from factory_cli.common import Context

    row = {"id": "I2", "type": "decision", "text": "Correct the count", "source": "prompt", **fields}
    monkeypatch.setattr(intent, "_committed", lambda ctx, ref="HEAD": "" if ref == "HEAD" else json.dumps(row))
    assert intent.branch_entries(Context(project, PLUGIN), "factory/t1") is None


def test_begin_distinguishes_a_new_ruling_from_a_checked_one(cli, project):
    decided(cli, project, seal=False)
    append = ("intent", "append", "--type", "decision", "--text")
    old = cli(project, *append, "t1: Use gross weight")[1]["id"]
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, *append, "Use net weight", "--supersedes", old)[0] == 0
    begin = ("begin", "t1", "--session", "h1", "--context")
    before = cli(project, *begin, env=HOST)[1]
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["error"]["code"] == "struck_line"
    (project / "weights.py").write_text("def weight(gross, tare): return gross - tare\n")
    (project / "test_net.py").write_text("from weights import weight\nassert weight(10, 2) == 8\n")
    git(project, "add", "weights.py", "test_net.py")
    git(project, "commit", "-qm", "Use net weight")
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    after = cli(project, *begin, env=HOST)[1]
    assert before["context"] == after["context"]
    assert before["phase"] == after["phase"] == "integrate"
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["sealed"]
    assert "net weight" not in before["next_step"] and "factory intent show" in before["next_step"]
    assert commands(before["next_step"]) == [["verify", "t1", "--session", "h1"]]
    assert "next_step" not in after


def test_check_pending_results_before_closing_a_verified_run(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    job = ("run", "job", "t1", "--session", "h1", "--job", "delivery", "--state")
    assert cli(project, *job, "started", env=HOST)[0] == 0
    code, result, _ = cli(project, *VERIFY, env=HOST)
    assert code == 0 and result["verdict"] == "pass"
    code, retry, _ = cli(project, *VERIFY, env=HOST)
    assert code == 1 and retry["error"]["code"] == "wrong_phase"
    for step in (result["brief"], retry["error"]["message"], note(cli, project),
                 cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]):
        assert step.index("outstanding job") < step.index("factory seal t1"), step
        assert "required results" in step
    assert cli(project, *job, "finished", "--exit-code", "0", env=HOST)[0] == 0
    resumed = note(cli, project)
    assert "outstanding job" not in resumed and "factory seal t1" in resumed
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["phase"] == "done"


def test_expired_owner_can_record_the_result_before_sealing(cli, project: Path):
    from test_runs import LATER

    verified(cli, project)
    job = ("run", "job", "t1", "--session", "h1", "--job", "delivery", "--state")
    assert cli(project, *job, "started", env=HOST)[0] == 0
    assert "factory run claim" not in note(cli, project)
    late = {**HOST, **LATER}
    reason = cli(project, "next", "--session", "h1", env=late)[1]["reason"]
    claim = "factory run claim t1 --session h1"
    assert reason.index(claim) < reason.index("outstanding job") < reason.index("factory seal t1")
    finish_job = (*job, "finished", "--exit-code", "0")
    assert cli(project, *finish_job, env=late)[1]["error"]["code"] == "claim_expired"
    assert cli(project, *shlex.split(claim)[1:], env=late)[0] == 0
    assert cli(project, *finish_job, env=late)[0] == 0
    later = {**HOST, "FACTORY_NOW": "2026-01-01T04:00:00Z"}
    ordinary = cli(project, "next", "--session", "h1", env=later)[1]["reason"]
    assert "factory seal t1" in ordinary and "factory run claim" not in ordinary


def test_owner_can_find_the_failed_check_before_retry_after_a_job(cli, project):
    from test_change_runner import begun
    from test_lean import DISCRIMINATING, example

    command = "grep -qx yes private-flag"
    begun(project, {"value.txt": "old\n", "private-flag": "yes\n"}, command)
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", "t1")[0] == 0
    (project / "value.txt").write_text("new\n")
    (project / "private-flag").write_text("no\n")
    owner = ("--session", "s")
    assert cli(project, "verify", "t1", *owner, "--whole-suite")[1]["verdict"] == "fail"
    job = ("run", "job", "t1", *owner, "--job", "labels", "--state")
    assert cli(project, *job, "started")[0] == 0
    pending = cli(project, "next", *owner)[1]["reason"]
    assert cli(project, *job, "finished", "--exit-code", "0")[0] == 0
    lookup = "sstack run show t1 --check test"
    before = cli(project, "run", "show", "t1")[1]
    returned = cli(project, "next", "--ticket", "t1", *owner)[1]["reason"]
    assert "Check for a result" in pending and "labels finished" in returned
    for text in (returned, pending, note(cli, project, "s")):
        assert lookup in text and text.index(lookup) < text.index("factory verify t1")
        assert "private-flag" not in text
    for args in ((), ("--session", "other")):
        assert lookup not in json.dumps(cli(project, "next", *args)[1])
    assert cli(project, "run", "show", "t1")[1] == before
    assert cli(project, "run", "release", "t1", *owner)[0] == 0
    recovery = cli(project, "next", *owner)[1]["reason"]
    assert "claim" in recovery and lookup not in recovery


def test_replacement_before_first_pass_precedes_a_saved_failure(cli, project, tmp_path):
    from test_assignment import SESSION, start

    start(cli, project)
    decision = ("intent", "append", "--type", "decision", "--ticket", "trip", "--text")
    source = cli(project, *decision, "private original")[1]["id"]
    revised = (*decision, "private replacement", "--supersedes", source)
    path = tmp_path / "receipt.json"
    path.write_text("[]")
    lookup = "sstack assignment trip --session owner"

    def advise():
        return (cli(project, "next", *SESSION)[1]["reason"], note(cli, project, "owner"))

    assert cli(project, *revised, "--pending")[0] == 0
    assert all(lookup not in text for text in advise())
    assert cli(project, "run", "advance", "trip", "verify", *SESSION)[0] == 0
    assert cli(project, "run", "verdict", "trip", *SESSION, "--verdict", "fail", "--evidence-file", str(path))[0] == 0
    assert all("sstack run show trip" in text for text in advise())
    assert cli(project, *revised)[0] == 0
    for text in advise():
        assert lookup in text and text.index(lookup) < text.index("factory verify trip")
        assert "private replacement" not in text and "private original" not in text
        assert "sstack run show" not in text
    assert "private replacement" in json.dumps(cli(project, "assignment", "trip", *SESSION)[1]["run"]["correction_review"])


def test_partial_historical_strike_cannot_break_private_recovery(project):
    from conftest import PLUGIN
    from factory_cli import next_step
    from factory_cli.common import Context

    ctx = Context(project=project, plugin_root=PLUGIN)
    history = [{"event": "struck", "detail": {}}, {"event": "advanced", "phase": "verify"},
               {"event": "verdict", "detail": {"verdict": "pass"}},
               {"event": "verdict", "detail": {"verdict": "fail"}}]
    record = dict(ticket="test", phase="build", branch="main", history=history)
    steps = next_step._work(ctx, record, "owner", True, owner_here=True)
    assert "sstack run show test" in steps[0] and "--check" not in steps[0]
    assert steps[-1].startswith("factory verify test")

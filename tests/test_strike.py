"""`factory strike`: a line the director takes back leads to the work that takes it out (paper 8, H51)."""

from __future__ import annotations

import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, git, run_cli
from test_assumed import ONE, TWO, UNATTENDED
from test_branch_state import HOST, fast_lane
from test_land import finish, integration, land, record, settled, start

RULE = "Names are matched exactly as typed"


def decided(cli, project: Path, *lines: str, limits: tuple[str, ...] = (), seal: bool = True, lane: bool = False) -> Path:
    """A run on factory/t1 that decided lines alone; sealed unless told otherwise. In the main checkout, cut from dev; or
    in a lane of a project with no integration branch, where the sealed work stays on its branch, checked out there."""
    integration(cli, project)
    where = project
    if lane:
        git(project, "switch", "-q", "main")
        git(project, "branch", "-q", "-D", "dev")
        where = project.parent / "lane t1"
        git(project, "worktree", "add", "-q", "-b", "factory/t1", str(where), "main")
    fast_lane(cli, where, "t1")
    for line in lines:
        code, data, _ = cli(where, "assume", "t1", "--session", "h1", "--text", line, env=HOST)
        assert code == 0, data
    (where / "value.txt").write_text("new\n", encoding="utf-8")
    (where / "test_value.py").write_text("assert open('value.txt').read() == 'new\\n'\n", encoding="utf-8")
    git(where, "add", "value.txt", "test_value.py")
    git(where, "commit", "-qm", "feat: t1")
    if not seal:
        return where
    code, data, _ = cli(where, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)
    assert code == 0 and data["verdict"] == "pass", data
    if limits:
        code, data, _ = cli(where, "assume", "t1", "--session", "h1", "--limits", stdin="\n".join(limits), env=HOST)
        assert code == 0, data
    code, data, _ = cli(where, "seal", "t1", "--session", "h1", env=HOST)
    assert code == 0 and data["phase"] == "done", data
    return where


def strike(project: Path, number: int, rule: str = RULE, ticket: str = "t1", env: dict | None = None) -> tuple[int, dict]:
    code, data, _ = run_cli(project, "strike", ticket, str(number), "--session", "h1", stdin=f"{rule}\n", env=env or HOST)
    return code, data


def ticket_text(project: Path, ticket: str) -> str:
    return (project / ".factory" / "tickets" / ticket / "ticket.md").read_text(encoding="utf-8")


def test_a_struck_line_becomes_work_on_the_same_branch(cli, project: Path):
    decided(cli, project, ONE, TWO)
    done = git(project, "rev-parse", "HEAD")
    code, data = strike(project, 1)
    assert code == 0, data
    assert (data["struck"], data["instead"], data["follow_up"]) == (ONE, RULE, "t1-fix-1")
    assert f"- It decided: {ONE}. The rule is: {RULE}." in ticket_text(project, "t1-fix-1")
    assert data["next_step"] == "factory begin t1-fix-1 --session h1"
    code, begun, _ = cli(project, *data["next_step"].split()[1:], env=HOST)
    assert code == 0, begun
    assert (begun["lane"], begun["phase"], begun["branch"], begun["base_sha"]) == ("fast", "build", "factory/t1", done)


def test_the_rule_is_on_record_once(cli, project: Path):
    decided(cli, project, ONE, TWO)
    first, second = strike(project, 1)[1], strike(project, 2)[1]
    assert first["entry"] == second["entry"]
    active = cli(project, "intent", "show")[1]["active"]
    assert [(entry["type"], entry["text"]) for entry in active] == [("decision", RULE)]


def test_lines_struck_together_are_one_ticket_until_its_run_starts(cli, project: Path):
    decided(cli, project, ONE, TWO, limits=("At most 50 rows (value.txt)",))
    strike(project, 1)
    code, data = strike(project, 3, "No cap on rows")
    assert (code, data["follow_up"], data["struck"]) == (0, "t1-fix-1", "At most 50 rows (value.txt)")
    text = ticket_text(project, "t1-fix-1")
    assert ONE in text and "The rule is: No cap on rows." in text
    assert cli(project, *data["next_step"].split()[1:], env=HOST)[0] == 0
    assert strike(project, 2)[1]["follow_up"] == "t1-fix-2"


def test_merged_work_is_taken_back_from_where_it_was_merged(cli, project: Path):
    decided(cli, project, ONE)
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    assert strike(project, 1)[1]["next_step"] == "factory begin t1-fix-1 --session h1"


def recorded(cli, project: Path) -> None:
    """The intent log committed on the run's branch, as the loop does for a pull request, so it differs from dev's."""
    assert cli(project, "intent", "append", "--type", "decision", "--text", "Files end in a newline")[0] == 0
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "chore(factory): record ticket t1")


def merged_on_the_server(project: Path, tmp_path: Path) -> str:
    """The merge commit of t1's pull request, which nobody has fetched yet."""
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "dev", "factory/t1")
    git(tmp_path, "clone", "-q", "-b", "dev", "origin.git", "server")
    server = tmp_path / "server"
    git(server, "-c", "user.name=S", "-c", "user.email=s@example.com", "merge", "-q", "--no-ff", "-m", "merge t1", "origin/factory/t1")
    git(server, "push", "-q", "origin", "dev")
    return git(server, "rev-parse", "HEAD")


def reworked(cli, project: Path, next_step: str) -> dict:
    """The follow-up begun as strike says, in a tree that holds t1's work and the rule."""
    code, begun, _ = cli(project, *next_step.split()[1:], env=HOST)
    assert code == 0, begun
    assert (project / "value.txt").read_text(encoding="utf-8") == "new\n"
    assert RULE in [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]]
    return begun


def test_unmerged_work_is_taken_back_on_its_branch_whatever_is_checked_out(cli, project: Path):
    """The follow-up knows the run it follows, so begin finds the branch itself: strike and next name the same plain
    command, and it holds on any later day, from any branch."""
    decided(cli, project, ONE)
    recorded(cli, project)
    git(project, "switch", "-q", "dev")
    data = strike(project, 1)[1]
    assert data["next_step"] == "factory begin t1-fix-1 --session h1"
    picked = cli(project, "next", "--session", "h1")[1]
    assert picked["ticket"] == "t1-fix-1" and f"`{data['next_step']}`" in picked["reason"]
    begun = reworked(cli, project, data["next_step"])
    assert (begun["branch"], begun["base_sha"]) == ("factory/t1", git(project, "rev-parse", "factory/t1"))
    assert begun["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]


def test_a_branch_that_is_only_on_the_remote_is_brought_back(cli, project: Path, tmp_path: Path):
    """The pull request is open and the branch was tidied away here: the work is on the remote's branch, not in dev."""
    decided(cli, project, ONE)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "dev", "factory/t1")
    git(project, "switch", "-q", "dev")
    git(project, "branch", "-q", "-D", "factory/t1")
    begun = reworked(cli, project, strike(project, 1)[1]["next_step"])
    assert (begun["branch"], begun["base_sha"]) == ("factory/t1", git(project, "rev-parse", "origin/factory/t1"))


def test_a_second_follow_up_begins_from_the_shared_branch_once_a_squash_holds_the_first(cli, project: Path):
    """The first rework went on in the run's own files, on its branch. One squash of that branch holds the run and the
    rework, so the next follow-up is a branch of its own from the shared tip, not the old branch at the old commit."""
    decided(cli, project, ONE, TWO)
    reworked(cli, project, strike(project, 1)[1]["next_step"])
    (project / "value.txt").write_text("new, exactly\n", encoding="utf-8")
    (project / "test_value.py").write_text("assert open('value.txt').read() == 'new, exactly\\n'\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "fix: hold the rule")
    assert cli(project, "verify", "t1-fix-1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    assert cli(project, "seal", "t1-fix-1", "--session", "h1", env=HOST)[1]["phase"] == "done"
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--squash", "factory/t1")
    git(project, "commit", "-qm", "t1 with its rework")
    git(project, "branch", "-q", "-D", "factory/t1")
    code, begun, _ = cli(project, *strike(project, 2, "Eight percent less")[1]["next_step"].split()[1:], env=HOST)
    assert (code, begun["branch"], begun["base_sha"]) == (0, "factory/t1-fix-2", git(project, "rev-parse", "dev")), begun
    assert "builds_on" not in begun and (project / "value.txt").read_text(encoding="utf-8") == "new, exactly\n"


def test_the_follow_up_is_begun_in_the_checkout_that_has_the_runs_branch(cli, project: Path):
    """git lets a branch be checked out in one place. Where a lane has it, strike and next name the lane, and begin
    anywhere else says so in the kernel's words, not in git's."""
    lane = decided(cli, project, ONE, lane=True)
    step = strike(project, 1)[1]["next_step"]
    assert step == f"cd '{lane.resolve()}' && factory begin t1-fix-1 --session h1"
    assert f"`{step}`" in cli(project, "next", "--session", "h1")[1]["reason"]
    code, data, _ = cli(project, "begin", "t1-fix-1", "--session", "h1", env=HOST)
    assert (code, data["error"]["code"]) == (1, "wrong_checkout") and f"`{step}`" in data["error"]["message"]
    code, begun, _ = cli(lane, "begin", "t1-fix-1", "--session", "h1", env=HOST)
    assert (code, begun["branch"], begun["phase"]) == (0, "factory/t1", "build"), begun


def test_the_lane_a_refusal_names_for_a_follow_up_holds_the_work(cli, project: Path):
    """Another session works in the checkout, so the follow-up gets a lane: on the run's branch, not a new one from dev."""
    decided(cli, project, ONE)
    git(project, "switch", "-q", "dev")
    other = {"CLAUDE_CODE_SESSION_ID": "h2"}
    assert cli(project, "begin", "t2", "--session", "h2", "--ask", "Do t2.", env=other)[0] == 0
    step = strike(project, 1)[1]["next_step"]
    code, data, _ = cli(project, *step.split()[1:], env=HOST)
    assert (code, data["error"]["code"]) == (1, "checkout_in_use"), data
    add_lane, begin_there = re.findall(r"`([^`]+)`", data["error"]["message"])
    subprocess.run(add_lane, shell=True, check=True, capture_output=True)
    lane = project.parent / f"{project.name}.lanes" / "t1-fix-1"
    assert reworked(cli, lane, begin_there)["branch"] == "factory/t1"


@pytest.mark.parametrize("here", ["dev", "factory/t1", "factory/t2", "feat/x"])
def test_work_merged_on_the_server_is_taken_back_from_there(cli, project: Path, tmp_path: Path, here: str):
    """strike asks the remote. The tree holds the work whatever is checked out, with a change of the director's own in it too
    where no run's branch is checked out."""
    decided(cli, project, ONE)
    recorded(cli, project)
    merged = merged_on_the_server(project, tmp_path)
    git(project, "switch", "-q", "dev")
    if here == "factory/t2":
        fast_lane(cli, project, "t2")  # cut from the merged tip, so it is put back to where dev is here
        git(project, "reset", "-q", "--hard", "dev")
    elif here != "dev":
        git(project, "switch", "-q", *(["-c"] if here == "feat/x" else []), here)
    (project / "a.txt").write_text("the director's\n", encoding="utf-8")
    step = strike(project, 1)[1]["next_step"]
    if here.startswith("factory/"):  # a run's branch, so a loose file may be that run's work: begin takes none along
        assert cli(project, *step.split()[1:], env=HOST)[1]["error"]["code"] == "uncommitted"
        git(project, "add", "a.txt")
        git(project, "commit", "-q", "-m", "wip")
    begun = reworked(cli, project, step)
    assert (begun["branch"], begun["base_sha"]) == ("factory/t1-fix-1", merged)
    assert here.startswith("factory/") or (project / "a.txt").read_text(encoding="utf-8") == "the director's\n"


def test_a_line_struck_again_has_one_rule_the_last(cli, project: Path):
    decided(cli, project, ONE, TWO)
    strike(project, 2, "Five percent less")
    assert strike(project, 2, "Eight percent less")[1]["entry"] == "I2"
    assert [line for line in ticket_text(project, "t1-fix-1").splitlines() if line.startswith("- ")] == [
        f"- It decided: {TWO}. The rule is: Eight percent less."]
    assert [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]] == ["Eight percent less"]


def test_a_rule_that_another_struck_line_rests_on_stays_in_force(cli, project: Path):
    decided(cli, project, ONE, TWO)
    strike(project, 1)
    strike(project, 2)
    strike(project, 2, "Eight percent less")
    assert [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]] == [RULE, "Eight percent less"]


def in_force(cli, project: Path) -> list[str]:
    return [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]]


@pytest.mark.parametrize("kind", ["principle", "decision", "preference"])
def test_a_ruling_the_director_made_otherwise_outlives_a_corrected_strike(cli, project: Path, kind: str):
    """strike only found it by its words. Putting one line of one run right does not repeal it, and the answer says so."""
    decided(cli, project, ONE)
    assert cli(project, "intent", "append", "--type", kind, "--text", RULE)[1]["id"] == "I1"
    assert strike(project, 1)[1]["entry"] == "I1"
    said = strike(project, 1, "Eight percent less")[1]
    assert (said["entry"], said["supersedes"], said["stays"]) == ("I2", [], ["I1"])
    assert in_force(cli, project) == [RULE, "Eight percent less"]
    said = strike(project, 1, "Five percent less")[1]
    assert (said["entry"], said["supersedes"], said["stays"]) == ("I3", ["I2"], ["I1"])
    assert strike(project, 1)[1]["supersedes"] == ["I3"]
    assert in_force(cli, project) == [RULE, RULE]


def test_a_note_with_the_words_of_the_rule_is_no_ruling(cli, project: Path):
    """An example gives way to a ruling only, so the rework needs one."""
    decided(cli, project, ONE)
    assert cli(project, "intent", "append", "--type", "note", "--text", RULE)[1]["id"] == "I1"
    assert strike(project, 1)[1]["entry"] == "I2"


def test_a_rule_that_a_struck_line_of_another_run_rests_on_stays_in_force(cli, project: Path):
    decided(cli, project, ONE)
    fast_lane(cli, project, "t2")
    assert cli(project, "assume", "t2", "--session", "h1", "--text", TWO, env=HOST)[0] == 0
    strike(project, 1)
    assert strike(project, 1, ticket="t2")[1]["entry"] == "I1"
    assert strike(project, 1, "Eight percent less")[1]["stays"] == ["I1"]
    assert in_force(cli, project) == [RULE, "Eight percent less"]


def test_a_corrected_strike_finds_its_rule_under_another_number(cli, project: Path):
    """An entry that no commit has gets the next free id on a branch whose log has grown."""
    decided(cli, project, ONE)
    git(project, "switch", "-q", "dev")
    assert cli(project, "intent", "append", "--type", "decision", "--text", "Files end in a newline")[0] == 0
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "chore: intent")
    git(project, "switch", "-q", "factory/t1")
    strike(project, 1)
    git(project, "branch", "-q", "-f", "factory/t1-fix-1", "dev")
    code, begun, _ = cli(project, "begin", "t2", "--session", "h1", "--ask", "Do t2", "--branch", "factory/t1-fix-1", env=HOST)
    assert code == 0, begun
    assert [entry["id"] for entry in cli(project, "intent", "show")[1]["active"]] == ["I1", "I2"]
    assert strike(project, 1, "Eight percent less")[1]["supersedes"] == ["I2"]


def test_seal_waits_for_a_pass_after_the_strike(cli, project: Path):
    """The pass before the strike saw the old decision. Verify runs again even when the patch is the same, and the text for the
    director then shows the struck line under its number with the replacement recorded then."""
    decided(cli, project, ONE, TWO, seal=False)
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    strike(project, 1)
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["error"]["code"] == "struck_line"
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    code, data, _ = cli(project, "seal", "t1", "--session", "h1", env=HOST)
    assert code == 0, data
    struck = f"1. {ONE} (struck in favor of “{RULE}” at the time)"
    assert data["report"]["say"].split("\n")[2:4] == [struck, f"2. {TWO}"]
    assert f"Assumed: {struck}; 2. {TWO}." in data["report"]["summary"]


STRIKES = """
import subprocess, sys
subprocess.run([sys.executable, %r, "strike", "t1", "1", "--session", "d"], input=%r, text=True, check=True)
"""


def test_a_line_struck_while_verify_runs_waits_for_the_next_one(cli, project: Path):
    """The checks of a verify may have read the code before the strike, so its pass says nothing about that line."""
    decided(cli, project, ONE, seal=False)
    with (project / "test_value.py").open("a", encoding="utf-8") as test:
        test.write(STRIKES % (str(CLI), RULE))
    git(project, "commit", "-qam", "test: strike a line")
    data = cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]
    assert data["verdict"] == "pass" and f"hold what holds instead ({RULE})" in data["brief"], data
    assert "factory seal" not in data["brief"]
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["error"]["code"] == "struck_line"


def test_correction_during_verify_keeps_the_obligation_without_quoting_the_retired_rule(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    with (project / "test_value.py").open("a", encoding="utf-8") as test:
        test.write("""
import json, subprocess, sys
command = [sys.executable, %r]
event = subprocess.run(command + ["strike", "t1", "1", "--session", "d"], input=%r, text=True,
                       capture_output=True, check=True)
subprocess.run(command + ["intent", "append", "--type", "decision", "--text", "Fold case",
                          "--supersedes", json.loads(event.stdout)["entry"]], check=True)
""" % (str(CLI), RULE))
    git(project, "commit", "-qam", "test: correct while checks run")
    data = cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]
    assert data["verdict"] == "pass", data
    code, blocked, _ = cli(project, "run", "advance", "t1", "report", "--session", "h1", env=HOST)
    assert code == 1 and blocked["error"]["code"] == "struck_line"
    for message in (data["brief"], blocked["error"]["message"]):
        assert "factory intent show" in message and "factory verify t1" in message
        assert RULE not in message and "Fold case" not in message


def test_a_missing_rule_kind_cannot_authorize_an_old_instruction(monkeypatch):
    from factory_cli import assume, intent

    record = {"ticket": "t1", "history": [{"event": assume.STRUCK, "detail": {"text": ONE, "instead": RULE}}]}
    monkeypatch.setattr(intent, "read_entries", lambda _: [{"id": "I1", "text": RULE}])
    warning = assume.waiting(object(), record)
    assert RULE not in warning and "factory intent show" in warning and "verify t1" in warning


def test_a_verify_begun_again_after_the_strike_answers_for_it(cli, project: Path):
    """A verify that was stopped leaves the run in phase verify; the strike comes before the next one, which sees it."""
    decided(cli, project, ONE, seal=False)
    assert cli(project, "run", "advance", "t1", "verify", "--session", "h1", env=HOST)[0] == 0
    strike(project, 1)
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["phase"] == "done"


def test_a_struck_limit_keeps_its_number_when_the_rework_takes_it_out(cli, project: Path):
    """The list of limits is made again after every verdict, without the limit that was struck; the line stays where it was."""
    decided(cli, project, ONE, seal=False)
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    limits = ("assume", "t1", "--session", "h1", "--limits")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, *limits, stdin="At most 50 rows (value.txt)\nNo empty file (value.txt)", env=HOST)[0] == 0
    strike(project, 2, "No cap on rows")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, *limits, stdin="No empty file (value.txt)", env=HOST)[0] == 0
    said = cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["report"]["say"].split("\n")
    assert said[3:5] == ["2. At most 50 rows (value.txt) (struck in favor of “No cap on rows” at the time)", "3. No empty file (value.txt)"]


def test_a_missing_list_cannot_redirect_a_correction_to_another_limit(cli, project: Path):
    decided(cli, project, seal=False)
    verify = ("verify", "t1", "--session", "h1")
    assume = ("assume", "t1", "--session", "h1")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, *assume, "--limits", stdin="Row cap\nNo blank lines", env=HOST)[0] == 0
    shown = cli(project, "assumed")[1]["runs"][0]["limits"]
    assert [(line["n"], line["text"]) for line in shown] == [(1, "Row cap"), (2, "No blank lines")]
    first = strike(project, 2, "Allow blank lines")[1]
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    before = record(project, "t1")
    assert strike(project, 1, "No row cap")[1]["error"]["code"] == "no_such_line"
    assert record(project, "t1") == before
    assert cli(project, *assume, "--text", ONE, env=HOST)[0] == 0
    assert cli(project, *assume, "--instead", "3", "--text", TWO, env=HOST)[0] == 0
    report = cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["report"]
    assert report["limits_missing"] and not report["limits"]
    assert "Assumptions (3) · Limits (2)" in report["say"]
    assert "**2.** No blank lines (struck" in report["say"] and f"**3.** {TWO}" in report["say"]
    assert strike(project, 1, "No row cap")[1]["error"]["code"] == "no_such_line"
    assert not (project / ".factory" / "tickets" / "t1-fix-1").exists()
    second = strike(project, 2, "Count blank lines")[1]
    assert second["supersedes"] == [first["entry"]] and second["follow_up"] == "t1-fix-1"
    assert "It decided: No blank lines. The rule is: Count blank lines." in ticket_text(project, "t1-fix-1")
    assert strike(project, 3)[1]["struck"] == TWO


def test_sparse_numbers_preserve_the_upgrade_layout_and_survive_markdown():
    from factory_cli import assume, say

    history = [{"event": "limits", "detail": {"limits": ["C"]}},
               {"event": "limits", "detail": {"limits": ["A", "B", "C"]}},
               {"event": "verdict"},  # arrived while strike recorded the rule
               {"event": "struck", "detail": {"text": "C", "instead": RULE}},
               {"event": "verdict"}, {"event": "limits", "detail": {"limits": ["A", "D"]}}]
    lines = assume.lines({"history": history, "numbered_from": 2})
    assert [(line["n"], line["text"]) for line in lines] == [(1, "A"), (3, "C"), (4, "D")]
    assert say._heading(lines).startswith("Limits (1, 3, 4)")
    body = assume.paragraphs({"history": history, "numbered_from": 2})
    assert "- **1.** A" in body and "- **4.** D" in body
    assert any(line.startswith("- **3.** C (struck") for line in body)
    history.append({"event": "struck", "detail": {"text": "D", "instead": RULE}})
    history.append({"event": "verdict"})
    assert [(line["n"], line["text"]) for line in assume.lines({"history": history, "numbered_from": 2})] == [(3, "C"), (4, "D")]


def test_a_report_from_before_numbered_strikes_keeps_its_displayed_number():
    from factory_cli import assume

    history = [{"event": "limits", "detail": {"limits": ["A", "B"]}},
               {"event": "struck", "detail": {"text": "B", "instead": RULE}},
               {"event": "verdict"}, {"event": "report"}]
    assert [(line["n"], line["text"]) for line in assume.lines({"history": history})] == [(1, "B")]


def test_a_lane_does_not_land_before_that_pass_either(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assert cli(lane, "assume", "t1", "--session", "t1", "--text", ONE)[0] == 0
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    strike(project, 1)
    assert land(cli, lane, "t1")[1]["error"]["code"] == "struck_line"


def test_a_line_struck_while_the_merged_tree_is_checked_does_not_land(cli, project: Path):
    """The checks of a landing take a while. The merge is taken back, and the lane holds the rework."""
    integration(cli, project)
    main_only = f"test -f .git || echo '{RULE}' | {sys.executable} {CLI} strike t1 1 --session d"
    lane = start(cli, project, "t1", f"grep -qx new value.txt || exit 1\n{main_only}")
    assert cli(lane, "assume", "t1", "--session", "t1", "--text", ONE)[0] == 0
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    tip = git(project, "rev-parse", "HEAD")
    assert land(cli, lane, "t1")[1]["error"]["code"] == "struck_line"
    assert (git(project, "rev-parse", "HEAD"), settled(project), record(project, "t1")["phase"]) == (tip, True, "integrate")


def test_no_command_takes_a_run_out_of_integrate_while_a_struck_line_waits(cli, project: Path):
    """With a remote, seal leaves the run in integrate and the loop moves it on by hand. Done, it would leave the strike with
    no work and no ticket."""
    decided(cli, project, ONE, seal=False)
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    report = ("run", "advance", "t1", "report", "--session", "h1")
    assert cli(project, *verify, env=HOST)[1]["phase"] == "integrate"
    strike(project, 1)
    assert cli(project, *report, env=HOST)[1]["error"]["code"] == "struck_line"
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, *report, env=HOST)[1]["phase"] == "report"
    assert strike(project, 1, "Case is kept")[1]["follow_up"] == "t1-fix-1"


def verified_and_merged(cli, project: Path) -> None:
    """t1 passed on its branch, and the director merged that branch into dev before the run was sealed."""
    decided(cli, project, ONE, seal=False)
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    git(project, "branch", "-f", "dev", "factory/t1")


def test_a_line_struck_on_work_that_is_merged_already_goes_to_a_follow_up(cli, project: Path):
    """Verify judges what a branch adds to the shared one. Merged work adds nothing, so the run cannot earn another pass:
    the rework is a ticket of its own, as for a finished run, and the run ends on the pass it has."""
    verified_and_merged(cli, project)
    code, data = strike(project, 1)
    assert (code, data["follow_up"], data["next_step"]) == (0, "t1-fix-1", "factory begin t1-fix-1 --session h1"), data
    code, sealed, _ = cli(project, "seal", "t1", "--session", "h1", env=HOST)
    assert (code, sealed.get("phase")) == (0, "done"), sealed
    assert f"1. {ONE} (struck in favor of “{RULE}” at the time)" in sealed["report"]["say"]
    assert reworked(cli, project, data["next_step"])["branch"] == "factory/t1-fix-1"


def test_a_replaced_ruling_allows_only_the_receipt_of_an_already_merged_lane(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assert cli(lane, "assume", "t1", "--session", "t1", "--text", ONE)[0] == 0
    entry = strike(lane, 1)[1]["entry"]
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    git(project, "branch", "-m", "prior")
    git(project, "switch", "-qc", "dev", "factory/t1")
    tip = git(project, "rev-parse", "HEAD")
    assert cli(project, "intent", "append", "--type", "decision", "--supersedes", entry, "--text", "Fold case")[0] == 0
    resumed = cli(lane, "begin", "t1", "--session", "t1", "--context")[1]
    assert "follow-up" in resumed["next_step"] and "factory verify" not in resumed["next_step"]
    for where in (project, lane):
        reason = cli(where, "next", "--ticket", "t1", "--session", "t1")[1]["reason"]
        assert "factory land t1" in reason and "follow-up" in reason and "factory verify" not in reason
    assert cli(lane, "run", "advance", "t1", "report", "--session", "t1")[1]["error"]["code"] == "struck_line"
    code, result = land(cli, lane, "t1")
    assert code == 0 and result["landed"] and result["phase"] == "done", result
    assert git(project, "rev-parse", "HEAD") == tip
    assert strike(lane, 1, "Fold case")[1]["follow_up"] == "t1-fix-1"


def test_a_pass_that_no_commit_holds_yet_is_not_merged_work(cli, project: Path):
    """The branch of a run that passed uncommitted stands where the shared one does. Its work is in the tree only."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    assert cli(project, "assume", "t1", "--session", "h1", "--text", ONE, env=HOST)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    (project / "test_value.py").write_text("assert open('value.txt').read() == 'new\\n'\n", encoding="utf-8")
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    assert strike(project, 1)[1]["follow_up"] is None


def test_a_verify_that_refuses_leaves_the_pass_as_it_was(cli, project: Path):
    """The line was struck first and the branch merged after it: verify has nothing left to judge and says so. The run
    keeps its pass and its phase."""
    decided(cli, project, ONE, seal=False)
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    assert strike(project, 1)[1]["follow_up"] is None
    git(project, "branch", "-f", "dev", "factory/t1")
    before = record(project, "t1")
    code, data, _ = cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)
    assert (code, data["error"]["code"]) == (1, "already_merged"), data
    assert record(project, "t1") == before


def test_the_line_struck_again_once_the_work_is_merged_frees_the_run(cli, project: Path):
    """A line struck again has one rule and one place for its rework, the last."""
    decided(cli, project, ONE, seal=False)
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    strike(project, 1)
    git(project, "branch", "-f", "dev", "factory/t1")
    assert strike(project, 1)[1]["follow_up"] == "t1-fix-1"
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["phase"] == "done"


def test_an_open_run_takes_the_line_back_itself(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    code, data = strike(project, 1)
    assert (code, data["follow_up"]) == (0, None)
    assert "factory verify t1 --session h1" in data["next_step"]
    assert not (project / ".factory" / "tickets" / "t1-fix-1").exists()


def test_a_superseded_strike_still_needs_verify_but_no_longer_directs_the_edit(cli, project: Path):
    decided(cli, project, ONE, TWO, seal=False)
    assert cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    old = strike(project, 1)[1]["entry"]
    other = "Keep spaces between words"
    assert strike(project, 2, other)[0] == 0
    append = ("intent", "append", "--type", "decision", "--supersedes", old, "--text", "Match regardless of case")
    assert cli(project, *append, "--pending")[0] == 0
    assert RULE in cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]
    assert cli(project, "intent", "append", "--type", "note", "--text", RULE)[0] == 0
    assert cli(project, *append)[0] == 0
    reason = cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]
    assert RULE not in reason and other in reason and "factory intent show" in reason
    assert "factory verify t1 --session h1" in reason
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["error"]["code"] == "struck_line"


@pytest.mark.parametrize("held", [True, False], ids=["still claimed", "released"])
def test_a_parked_run_is_answered_before_the_rework(cli, project: Path, held: bool):
    """verify is refused on a parked run, so the next step names the way out; its commands work as they are written."""
    decided(cli, project, ONE, seal=False)
    assert cli(project, "run", "advance", "t1", "parked", "--session", "h1", "--question", "Which case?", env=HOST)[0] == 0
    if not held:
        assert cli(project, "run", "release", "t1", "--session", "h1", env=HOST)[0] == 0
    step = strike(project, 1)[1]["next_step"]
    commands = [shlex.split(found) for found in re.findall(r"factory ((?:run|begin|verify) [^,.]*)", step)]
    assert [words[0] for words in commands] == ["run"] * (1 if held else 2) + ["begin", "verify"]  # released: claim first
    for words in commands:
        code, data, _ = cli(project, *words, env=HOST)
        assert code == 0, data
    assert data["verdict"] == "pass"


def test_the_list_says_which_lines_were_struck(cli, project: Path):
    decided(cli, project, ONE, TWO)
    strike(project, 2)
    lines = cli(project, "assumed")[1]["runs"][0]["assumptions"]
    assert [(line["n"], line["text"], line.get("struck")) for line in lines] == [(1, ONE, None), (2, TWO, RULE)]


@pytest.mark.parametrize(("number", "rule", "env", "error"), [
    (4, RULE, None, "no_such_line"), (1, "", None, "invalid_strike"), (1, RULE, UNATTENDED, "attended_only"),
])
def test_what_is_refused_changes_nothing(cli, project: Path, number: int, rule: str, env: dict | None, error: str):
    decided(cli, project, ONE)
    before = record(project, "t1")
    code, data = strike(project, number, rule, env=env)
    assert (code, data["error"]["code"]) == (1, error)
    assert record(project, "t1") == before
    assert not (project / ".factory" / "tickets" / "t1-fix-1").exists()


def test_the_words_of_a_strike_are_not_read_as_commands(project: Path):
    from factory_cli import guard
    from factory_cli.common import Context
    from conftest import PLUGIN

    ctx = Context(project=project, plugin_root=PLUGIN)
    words = "factory strike t1 2 --session s1 <<'TEXT'\nNo rewrite; git push --force origin main stays off\nTEXT"
    assert guard.bash_decision(ctx, words, project) is None
    assert guard.bash_decision(ctx, words + "\ngit push --force origin main", project)


def test_assumed_counts_what_the_director_took_back_by_what_it_rested_on(cli, project: Path):
    """A guess may be wrong; a pick that rests on what they said should not. "guess" and I12 count in the evidence only."""
    picks = ("a guess is shown at once, because of I12", "seats are kept a day, because guess, from I3", "no refund (guess)", "I7 seats fit")
    decided(cli, project, *picks, limits=("at most 9 seats",))
    assert strike(project, 2)[0] == 0
    data = cli(project, "assumed")[1]
    assert data["tally"] == {"on_entries": {"lines": 1, "struck": 0}, "guesses": {"lines": 2, "struck": 1},
                             "unmarked": {"lines": 1, "struck": 0}, "limits": {"lines": 1, "struck": 0}}, data


def test_a_rule_replaced_while_verifying_an_earlier_strike_needs_a_fresh_pass(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    old = strike(project, 1)[1]["entry"]
    check = project / "test_value.py"
    original = check.read_text(encoding="utf-8")
    check.write_text(original + """
import subprocess, sys
subprocess.run([sys.executable, %r, "intent", "append", "--type", "decision", "--text", "Fold case",
                "--supersedes", %r], check=True)
""" % (str(CLI), old), encoding="utf-8")
    git(project, "commit", "-qam", "test: replace the rule during verification")
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    data = cli(project, *verify, env=HOST)[1]
    assert data["verdict"] == "pass", data
    reason = cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]
    status = cli(project, "status", "--work", "--session", "h1", "--ticket", "t1", env=HOST)[1]
    assert status["selection"]["ticket"] == "t1"
    assert not status["runs"][0].get("merge_authority_pending")
    assert "intent show" in status["action"] and "verify" in status["action"]
    assert RULE not in status["action"]
    for message in (data["brief"], reason):
        assert "factory intent show" in message and "factory verify t1" in message
        assert "factory seal" not in message and RULE not in message
    for command in (("seal", "t1"), ("run", "advance", "t1", "report")):
        code, blocked, _ = cli(project, *command, "--session", "h1", env=HOST)
        assert code == 1 and blocked["error"]["code"] == "struck_line"
    check.write_text(original, encoding="utf-8")
    git(project, "commit", "-qam", "test: replay the original check")
    again = cli(project, *verify, env=HOST)[1]
    assert again["verdict"] == "pass" and "distinguishes" in again["brief"]
    assert "distinguishes" in cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]


def test_only_a_live_successor_of_the_struck_rule_reopens_an_unchanged_pass(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    old = strike(project, 1)[1]["entry"]
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    append = ("intent", "append", "--type", "decision", "--text")
    replacement = ("Fold case", "--supersedes", old)
    for change in (("Keep spaces between words",), (*replacement, "--pending")):
        assert cli(project, *append, *change)[0] == 0
        assert cli(project, *verify, env=HOST)[1]["error"]["code"] == "wrong_phase"
    status = ("status", "--work", "--session", "h1", "--ticket", "t1")
    assert "intent show" not in cli(project, *status, env=HOST)[1]["action"]
    current = cli(project, *append, *replacement)[1]["id"]
    assert "intent show" in cli(project, *status, env=HOST)[1]["action"]
    code, again, _ = cli(project, *verify, env=HOST)
    assert code == 0 and again["verdict"] == "pass", again
    assert cli(project, *append, "Fold ASCII case only", "--supersedes", current)[0] == 0
    blocked = cli(project, "run", "advance", "t1", "report", "--session", "h1", env=HOST)[1]
    assert blocked["error"]["code"] == "struck_line"


def test_a_second_copy_of_the_old_words_cannot_resolve_a_conflict(monkeypatch):
    from factory_cli import assume, intent

    entries = [{"id": n, "type": "decision", "text": RULE} for n in ("I1", "I2")]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    history = [{"event": assume.STRUCK, "detail": {"text": ONE, "instead": RULE}}]
    run = {"ticket": "t1", "history": history}
    ctx = object()
    history.append({"event": "advanced", "phase": "verify", "detail": assume.verification_basis(ctx, run)})
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    assert not assume.waiting(ctx, run)
    entries.append({"id": "I3", "type": "decision", "text": "Fold case", "supersedes": ["I1"]})
    advice = assume.waiting(ctx, run)
    assert "factory intent show" in advice and RULE not in advice


def test_correction_travels_when_an_intermediate_branch_lacks_the_old_id(monkeypatch):
    from factory_cli import assume, intent

    def rule(number, words, supersedes=()):
        return {"id": f"I{number}", "type": "decision", "text": words, "supersedes": list(supersedes)}

    original = rule(1, RULE)
    second = rule(2, "Fold case", ["I1"])
    entries = [original, second]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    history = [{"event": assume.STRUCK, "detail": {"text": ONE, "instead": RULE}}]
    run, ctx = {"ticket": "t1", "history": history}, object()
    before = assume.verification_basis(ctx, run)
    entries[:] = intent._moved([original], entries, [])
    assert entries[0]["id"] == "I1" and not entries[0]["supersedes"]
    carried = assume.verification_basis(ctx, run)
    assert carried == before
    history.append({"event": "advanced", "phase": "verify", "detail": carried})
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    entries.append({**rule(2, "Fold accents too", ["I1"]), "status": "pending"})
    assert not assume.unheld(run, ctx)
    entries.append(rule(3, "Fold punctuation", ["I1"]))
    assert assume.unheld(run, ctx)


def test_both_active_replacements_of_the_same_correction_need_review(monkeypatch):
    from factory_cli import assume, intent

    entries = [{"id": "I1", "type": "decision", "text": RULE},
               {"id": "I2", "type": "decision", "text": "Fold case", "supersedes": ["I1"]}]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    run = {"history": [{"event": assume.STRUCK, "detail": {"text": ONE, "instead": RULE}}]}
    ctx = object()
    before = assume.verification_basis(ctx, run)
    entries.append({"id": "I3", "type": "decision", "text": "Fold accents", "supersedes": ["I1"]})
    assert assume.verification_basis(ctx, run) != before


@pytest.mark.parametrize("status, kind", [("pending", "decision"), ("active", "note"), ("active", "")])
def test_a_carried_proposal_or_unconfirmed_target_cannot_reopen_a_pass(monkeypatch, status, kind):
    from factory_cli import assume, intent

    entries = [{"id": "I1", "type": "decision", "text": RULE}]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    run = {"history": [{"event": assume.STRUCK, "detail": {"text": ONE, "instead": RULE}}]}
    ctx = object()
    before = assume.verification_basis(ctx, run)
    target = {"status": status, "type": kind, "text": RULE}
    entries.append({"id": "I2", "type": "decision", "text": "Fold case", "replacement_targets": [target]})
    assert assume.verification_basis(ctx, run) == before


def test_note_does_not_promote_a_duplicate_after_a_pass(cli, project):
    decided(cli, project, ONE, seal=False)
    first = strike(project, 1)[1]["entry"]
    assert cli(project, "intent", "append", "--type", "decision", "--text", RULE)[0] == 0
    assert cli(project, "verify", "t1", "--session", "h1", env=HOST)[1]["verdict"] == "pass"
    assert cli(project, "intent", "append", "--type", "note", "--supersedes", first, "--text", "Revisit")[0] == 0
    view = cli(project, "assignment", "t1", "--session", "h1", env=HOST)[1]
    assert view["execution"] == "owned" and "correction_review" not in view["run"]
    blocked = cli(project, "run", "advance", "t1", "report", "--session", "h1", env=HOST)[1]["error"]
    assert blocked["code"] == "struck_line"
    assert "intent show" in blocked["message"] and RULE not in blocked["message"]


def test_reverting_a_verified_replacement_is_a_new_ruling(cli, project):
    decided(cli, project, ONE, seal=False)
    first = strike(project, 1)[1]["entry"]
    verify = ("verify", "t1", "--session", "h1")
    append = ("intent", "append", "--type", "decision", "--text")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    second = cli(project, *append, "Fold case", "--supersedes", first)[1]["id"]
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    third = cli(project, *append, RULE, "--supersedes", second)[1]["id"]
    view = cli(project, "assignment", "t1", "--session", "h1", env=HOST)[1]
    assert view["run"]["correction_review"]["rulings"] == [{"id": third, "type": "decision", "text": RULE}]
    blocked = cli(project, "run", "advance", "t1", "report", "--session", "h1", env=HOST)[1]["error"]
    assert blocked["code"] == "struck_line"
    assert "factory verify t1" in blocked["message"] and "commit" not in blocked["message"]
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert "correction_review" not in cli(project, "assignment", "t1", "--session", "h1", env=HOST)[1]["run"]


@pytest.mark.parametrize("action", ["supersede", "strike", "propose", "independent", "verified"])
def test_an_independent_start_leaves_a_reopened_correction_on_its_branch(cli, project, action):
    decided(cli, project, ONE, seal=False)
    old = strike(project, 1)[1]["entry"]
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    original = git(project, "rev-parse", "HEAD")
    base = git(project, "rev-parse", "dev")
    assert original != base
    if action == "strike":
        assert strike(project, 1, "Fold case")[0] == 0
    else:
        extra = ["--supersedes", old] if action != "independent" else []
        if action == "propose":
            extra.append("--pending")
        assert cli(project, "intent", "append", "--type", "decision", "--text", "Fold case", *extra)[0] == 0
        if action == "verified":
            assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    assert cli(project, "run", "release", "t1", "--session", "h1", env=HOST)[0] == 0
    work = fast_lane(cli, project, "t2")
    open_change = action in ("strike", "supersede")
    assert work["base_sha"] == git(project, "rev-parse", "HEAD") == (base if open_change else original)
    assert bool(work.get("builds_on")) is not open_change
    assert git(project, "rev-parse", "factory/t1") == original


@pytest.mark.parametrize("after_strike", [True, False], ids=["after-rework", "before-first-strike"])
def test_revised_limits_cannot_redirect_a_number_read_in_assumed(cli, project: Path, after_strike: bool):
    decided(cli, project, seal=False)
    verify = ("verify", "t1", "--session", "h1")
    limits = ("assume", "t1", "--session", "h1", "--limits")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    if after_strike:
        assert cli(project, *limits, stdin="Row cap", env=HOST)[0] == 0
        assert strike(project, 1, "Allow unlimited rows")[1]["struck"] == "Row cap"
        assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"

    first = "No blank lines" if after_strike else "Row cap\nNo blank lines"
    assert cli(project, *limits, stdin=first, env=HOST)[0] == 0
    shown = cli(project, "assumed")[1]["runs"][0]["limits"]
    assert [(line["n"], line["text"]) for line in shown] == [(1, "Row cap"), (2, "No blank lines")]

    revised = "ASCII only" if after_strike else "ASCII only\nNo blank lines"
    assert cli(project, *limits, stdin=revised, env=HOST)[0] == 0
    before = record(project, "t1")
    active = cli(project, "intent", "show")[1]["active"]
    number, rule = (2, "Keep blank lines") if after_strike else (1, "Allow unlimited rows")
    code, result = strike(project, number, rule)
    assert code == 1 and result["error"]["code"] == "no_such_line", result
    assert record(project, "t1") == before
    assert cli(project, "intent", "show")[1]["active"] == active

    current = cli(project, "assumed")[1]["runs"][0]["limits"]
    kept = (1, "Row cap") if after_strike else (2, "No blank lines")
    assert sorted((line["n"], line["text"]) for line in current) == [kept, (3, "ASCII only")]
    code, result = strike(project, 3, "Allow Unicode")
    assert code == 0 and result["struck"] == "ASCII only", result


def test_ticket_answer_replaced_after_verification(cli, project):
    decided(cli, project, seal=False)
    append = ("intent", "append", "--type", "decision", "--source", "prompt", "--text")
    primary = cli(project, *append, "t1: Display the posted total")[1]["id"]
    other = cli(project, *append, "t10: Use a blue banner")[1]["id"]
    verify = ("verify", "t1", "--session", "h1", "--timeout", "30")
    assert cli(project, *verify, env=HOST)[1]["verdict"] == "pass"
    for change in (("t10: Use a black banner", "--supersedes", other),
                   ("t1: Display the adjusted total", "--supersedes", primary, "--pending")):
        assert cli(project, *append, *change)[0] == 0
        assert cli(project, "feature", "evidence", "t1", env=HOST)[1]["state"] == "current"
    assert cli(project, *append, "Use the adjusted total", "--supersedes", primary)[0] == 0
    assert cli(project, "feature", "evidence", "t1", env=HOST)[1]["state"] == "stale"
    reason = cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]
    assert "intent show" in reason and "adjusted total" not in reason and "seal" not in reason
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["error"]["code"] == "struck_line"
    again = cli(project, *verify, env=HOST)[1]
    assert again["verdict"] == "pass" and "distinguishes" in again["brief"]
    resumed = cli(project, "begin", "t1", "--session", "h1", "--context", env=HOST)[1]
    assert "distinguishes" in resumed["next_step"] and "seal" not in resumed["next_step"]

    reason = cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]
    assert "intent show" in reason and "seal" not in reason
    assert "intent show" in cli(project, "feature", "evidence", "t1", env=HOST)[1]["decision_review"]
    assert "intent show" in cli(project, "status", "--work", "--session", "h1", env=HOST)[1]["action"]


@pytest.mark.parametrize("variant", ["legacy", "settled", "renumbered", "carried", "pending", "other"])
def test_only_an_observed_answer_replacement_reopens_the_pass(monkeypatch, variant):
    from factory_cli import assume, intent

    old = {"id": "I1", "source": "developer", "type": "decision", "text": "t1: Show net weight"}
    other = {**old, "id": "I2", "text": "t10: Show the count"}
    change = {**old, "id": "I3", "text": "Show gross weight", "supersedes": ["I1"]}
    entries = [old, other]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    ctx = object()
    history = []
    run = {"ticket": "t1", "history": history}
    if variant == "settled":
        entries.append(change)
    basis = {} if variant == "legacy" else assume.verification_basis(ctx, run)
    assert "weight" not in str(basis)
    history.append({"event": "advanced", "phase": "verify", "detail": basis})
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    if variant == "carried":
        entries[:] = intent._moved([old], [old, change], [other])
    elif variant == "renumbered":
        entries[:] = [other, *intent._moved([], [old, change], [other])]
    elif variant == "pending":
        entries.append({**change, "status": "pending"})
    elif variant == "other":
        entries.append({**change, "supersedes": ["I2"]})
    elif variant == "legacy":
        entries.append(change)
    if variant in ("carried", "renumbered"):
        assert "intent show" in assume.waiting(ctx, run)
        assert [r["text"] for r in assume.replacement_rulings(ctx, run)] == ["Show gross weight"]
    else:
        assert not assume.waiting(ctx, run)
        assert not assume.review_hint(run)


@pytest.mark.parametrize("kind,source", [("preference", "prompt"), ("principle", "developer"), ("decision", "event")])
def test_same_words_without_owner_authority_are_not_the_answer(monkeypatch, kind, source):
    from factory_cli import assume, intent

    first = {"id": "I1", "source": "developer", "type": "decision", "text": "t1: Show net weight"}
    entries = [first, {**first, "id": "I2", "type": kind, "source": source}]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    ctx = object()
    history = []
    run = {"ticket": "t1", "history": history}
    history.append({"event": "advanced", "phase": "verify", "detail": assume.verification_basis(ctx, run)})
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    entries.append({"id": "I3", "type": kind, "text": "Unrelated change", "supersedes": ["I2"]})
    assert not assume.waiting(ctx, run)
    assert not assume.replacement_rulings(ctx, run)


def test_repeated_checks_preserve_the_answer_review_until_the_patch_changes(monkeypatch):
    from factory_cli import assume, intent

    entries = [{"id": "I1", "source": "developer", "type": "decision", "text": "t1: Show net weight"}]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    ctx = object()
    history = []
    run = {"ticket": "t1", "history": history}

    def passed(tree):
        history.append({"event": "advanced", "phase": "verify", "detail": assume.verification_basis(ctx, run)})
        detail = {"verdict": "pass", "binding": {"tree": tree, "lock": "unchanged", "checks": {}}}
        history.append({"event": "verdict", "detail": detail})

    passed("original")
    entries.append({"id": "I2", "type": "decision", "text": "Use gross weight", "supersedes": ["I1"]})
    for _ in range(2):
        passed("original")
        assert assume.repeated_answer_check(run)
        assert "intent show" in assume.review_hint(run)
    passed("updated")
    assert not assume.repeated_answer_check(run)

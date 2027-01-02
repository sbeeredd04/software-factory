"""Run state does not depend on the checked-out branch (Phase A finding d).

Run records and claims are ignored by git and live only in the main checkout's .factory/, and a
run begun on another run's branch gets its own branch. It starts where that run stands: from its
branch once its work is verified, else from what it was cut from, and from the integration branch
once that holds the work.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from test_land import integration, record

HOST = {"CLAUDE_CODE_SESSION_ID": "h1"}
CHECK = "grep -qx {ticket} {ticket}.txt"


def fast_lane(cli, project: Path, ticket: str) -> dict:
    code, data, _ = cli(project, "begin", ticket, "--session", "h1", "--ask", f"Do {ticket}.", env=HOST)
    assert code == 0, data
    return data


def test_run_records_are_ignored_and_survive_a_branch_switch(cli, project):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    before = record(project, "t1")
    assert git(project, "check-ignore", ".factory/runs/t1.json") == ".factory/runs/t1.json"
    git(project, "switch", "-q", "dev")
    assert record(project, "t1") == before
    assert git(project, "status", "--porcelain", "--ignored=no", ".factory/runs") == ""


def test_a_run_begun_on_another_runs_branch_gets_its_own_branch_from_the_integration_tip(cli, project):
    integration(cli, project)
    dev = git(project, "rev-parse", "dev")
    fast_lane(cli, project, "t1")
    (project / "a.txt").write_text("t1\n", encoding="utf-8")
    git(project, "commit", "-qam", "t1 work")
    fast_lane(cli, project, "t2")
    assert git(project, "branch", "--show-current") == "factory/t2"
    assert record(project, "t2")["branch"] == "factory/t2"
    assert record(project, "t2")["base_sha"] == dev
    assert git(project, "rev-parse", "HEAD") == dev


def test_setup_untracks_run_records_an_older_install_committed(cli, project):
    integration(cli, project)
    runs = project / ".factory" / "runs"
    (runs / "t9.json").write_text("{}\n", encoding="utf-8")
    git(project, "add", "-f", ".factory/runs/t9.json")
    git(project, "commit", "-qm", "old install tracked a record")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    assert git(project, "ls-files", ".factory/runs") == ""
    assert (runs / "t9.json").is_file()


def done(cli, project: Path, ticket: str, example: bool = False) -> dict:
    """A whole run in the fast lane: begun on the branch that is checked out, verified, committed and sealed."""
    begun = fast_lane(cli, project, ticket)
    if example:
        folder = project / ".factory" / "tickets" / ticket / "examples"
        folder.mkdir(parents=True)
        (folder / "accept-it.sh").write_text(
            f"# run: sh .factory/tickets/{ticket}/examples/accept-it.sh\n{CHECK.format(ticket=ticket)}\n", encoding="utf-8")
        (folder / "NO_REJECT.md").write_text("Nothing to refuse.\n", encoding="utf-8")
        code, data, _ = cli(project, "freeze", ticket)
        assert code == 0, data
    (project / f"{ticket}.txt").write_text(f"{ticket}\n", encoding="utf-8")
    (project / f"test_{ticket}.py").write_text(
        f"import pathlib\nassert pathlib.Path('{ticket}.txt').read_text() == '{ticket}\\n'\n", encoding="utf-8")
    git(project, "add", f"{ticket}.txt", f"test_{ticket}.py")
    git(project, "commit", "-qm", f"feat: {ticket}")
    code, data, _ = cli(project, "verify", ticket, "--session", "h1", "--timeout", "30", env=HOST)
    assert code == 0 and data["verdict"] == "pass", data
    code, sealed, _ = cli(project, "seal", ticket, "--session", "h1", env=HOST)
    assert code == 0, sealed
    return {"begun": begun, "verified": data, "report": sealed["report"], "phase": sealed["phase"]}


def test_a_second_ask_starts_with_the_first_ones_work_in_the_tree(cli, project):
    integration(cli, project)
    assert "builds_on" not in done(cli, project, "t1")["begun"]
    first = git(project, "rev-parse", "HEAD")
    begun = fast_lane(cli, project, "t2")
    assert (project / "t1.txt").is_file()
    assert (begun["base_sha"], begun["branch"]) == (first, "factory/t2")
    assert begun["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]


@pytest.mark.parametrize("committed", [True, False], ids=["committed", "staged"])
def test_a_detached_head_at_verify_belongs_to_the_run_only_if_it_holds_the_patch(cli, project, committed):
    from factory_cli import unmerged
    from factory_cli.common import Context
    from test_verify_draft import SESSION, TICKET, staged_correction

    staged_correction(cli, project)
    if committed:
        git(project, "commit", "-qm", "correct greeting")
    head = git(project, "rev-parse", "HEAD")
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["verdict"] == "pass"
    assert cli(project, "run", "release", TICKET, "--session", SESSION)[0] == 0
    if not committed:
        git(project, "commit", "-qm", "correct greeting")
    git(project, "add", ".factory/tickets")
    git(project, "commit", "-qm", "save the ticket")
    git(project, "switch", "-q", "--detach", head)
    if not committed:
        assert unmerged.on(Context(project, PLUGIN), "t2", None) is None
        return
    notes = project / "notes.txt"
    notes.write_text("keep me\n", encoding="utf-8")
    code, data, _ = cli(project, "begin", "t2", "--session", "h1", "--ask", "Do t2.", env=HOST)
    assert code == 1 and data["error"]["code"] == "uncommitted", data
    assert git(project, "branch", "--show-current") == "" and git(project, "rev-parse", "HEAD") == head
    assert notes.read_text(encoding="utf-8") == "keep me\n" and not (project / ".factory/runs/t2.json").exists()


def test_a_ruling_recorded_in_the_first_run_holds_in_the_second(cli, project):
    integration(cli, project)
    done(cli, project, "t1")
    assert cli(project, "intent", "append", "--type", "decision", "--text", "Infants are not passengers")[0] == 0
    fast_lane(cli, project, "t2")
    assert [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]] == ["Infants are not passengers"]
    assert "Infants are not passengers" in (project / ".factory" / "intent" / "INTENT.md").read_text(encoding="utf-8")


def test_work_the_integration_branch_holds_is_not_built_on_a_second_time(cli, project):
    integration(cli, project)
    done(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    dev = git(project, "rev-parse", "dev")
    git(project, "switch", "-q", "factory/t1")
    begun = fast_lane(cli, project, "t2")
    assert begun["base_sha"] == dev
    assert "builds_on" not in begun


def test_after_unfinished_work_the_next_run_starts_from_the_last_verified_one(cli, project):
    integration(cli, project)
    done(cli, project, "t1")
    first = git(project, "rev-parse", "HEAD")
    fast_lane(cli, project, "t2")
    (project / "a.txt").write_text("half done\n", encoding="utf-8")
    git(project, "commit", "-qam", "t2, not verified")
    begun = fast_lane(cli, project, "t3")
    assert begun["base_sha"] == first
    assert begun["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]
    assert (project / "a.txt").read_text(encoding="utf-8") == "1\n"


def test_a_remote_keeps_unattended_pull_requests_apart_unless_the_ticket_comes_after_another(cli, project, tmp_path):
    integration(cli, project)
    dev = git(project, "rev-parse", "dev")
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    assert done(cli, project, "t1")["phase"] == "integrate"
    first = git(project, "rev-parse", "HEAD")
    sys.path.insert(0, str(PLUGIN))
    from factory_cli import begin, project as marks
    from factory_cli.common import Context

    ctx = Context(project=project, plugin_root=PLUGIN)
    (project / ".factory" / "tickets" / "t3").mkdir()
    (project / ".factory" / "tickets" / "t3" / "ticket.md").write_text("---\nafter: [t1]\n---\n\nDo t3.\n", encoding="utf-8")
    was, marks.unattended = marks.unattended, lambda _ctx: True
    try:
        assert begin._default_base(ctx, "t2", None) == dev
        assert begin._default_base(ctx, "t3", None) == first
    finally:
        marks.unattended = was
    assert begin._default_base(ctx, "t2", None) == first


def test_work_merged_on_the_server_is_in_the_next_runs_tree(cli, project, tmp_path):
    integration(cli, project)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "-u", "origin", "dev")
    done(cli, project, "t1")
    git(project, "push", "-q", "origin", "factory/t1")
    git(tmp_path, "clone", "-q", "-b", "dev", "origin.git", "server")
    server = tmp_path / "server"
    git(server, "-c", "user.name=S", "-c", "user.email=s@example.com", "merge", "-q", "--no-ff", "-m", "merge t1", "origin/factory/t1")
    git(server, "push", "-q", "origin", "dev")
    merged = git(server, "rev-parse", "HEAD")
    assert fast_lane(cli, project, "t2")["base_sha"] == merged
    git(project, "switch", "-q", "dev")
    assert fast_lane(cli, project, "t3")["base_sha"] == merged
    assert (project / "t1.txt").is_file()


def test_a_run_is_taken_up_again_from_another_branch_without_the_ask(cli, project):
    """Its ticket is committed on its own branch, so begin goes there before it reads it, and writes none."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    git(project, "add", ".factory/tickets/t1")
    git(project, "commit", "-qm", "chore(factory): record ticket t1")
    git(project, "switch", "-q", "dev")
    code, begun, _ = cli(project, "begin", "t1", "--session", "h1", env=HOST)
    assert (code, begun["branch"], begun["created_ticket"]) == (0, "factory/t1", False), begun
    assert git(project, "branch", "--show-current") == "factory/t1"
    assert git(project, "status", "--porcelain", ".factory/tickets") == ""


def squash(server: Path) -> None:
    git(server, "merge", "-q", "--squash", "origin/factory/t1")
    git(server, "commit", "-q", "-m", "feat: t1 (#1)")


def again(server: Path) -> None:
    git(server, "cherry-pick", "origin/factory/t1")


@pytest.mark.parametrize("merge", [squash, again], ids=["squash merge", "rebase merge"])
def test_work_the_server_merged_as_commits_of_its_own_counts_as_merged(cli, project, tmp_path, merge):
    """The shared branch holds the work, though no commit of the run's branch, and has changed the same file since."""
    integration(cli, project)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "-u", "origin", "dev")
    done(cli, project, "t1")
    git(project, "push", "-q", "origin", "factory/t1")
    git(tmp_path, "clone", "-q", "-b", "dev", "origin.git", "server")
    server = tmp_path / "server"
    git(server, "config", "user.name", "S")
    git(server, "config", "user.email", "s@example.com")
    merge(server)
    (server / "t1.txt").write_text("t1, and more\n", encoding="utf-8")
    git(server, "commit", "-q", "-am", "feat: more")
    git(server, "push", "-q", "origin", "dev")
    begun = fast_lane(cli, project, "t2")
    assert begun["base_sha"] == git(server, "rev-parse", "HEAD") and "builds_on" not in begun and "left_behind" not in begun


def comes_after(project: Path, ticket: str, after: str) -> None:
    (project / ".factory" / "tickets" / ticket).mkdir()
    (project / ".factory" / "tickets" / ticket / "ticket.md").write_text(
        f"---\nafter: [{after}]\n---\n\nDo {ticket}.\n\nlane: fast\n", encoding="utf-8")


def test_a_ticket_starts_from_the_work_it_comes_after_not_from_the_branch_checked_out(cli, project):
    integration(cli, project)
    done(cli, project, "t1")
    first = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "dev")
    done(cli, project, "t3")
    comes_after(project, "t2", "t1")
    code, begun, _ = cli(project, "begin", "t2", "--session", "h1", env=HOST)
    assert (code, begun["base_sha"]) == (0, first), begun
    assert begun["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]
    assert (project / "t1.txt").is_file() and not (project / "t3.txt").exists()


def test_a_ticket_that_comes_after_work_on_two_branches_is_not_begun_on_one_of_them(cli, project):
    integration(cli, project)
    done(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    done(cli, project, "t3")
    comes_after(project, "t2", "t1, t3")
    code, data, _ = cli(project, "begin", "t2", "--session", "h1", env=HOST)
    assert (code, data["error"]["code"]) == (1, "after_apart"), data
    assert "t1, t3" in data["error"]["message"]


def test_a_branch_named_at_begin_is_worked_on_from_its_own_tip(cli, project):
    """Its older commits are not this run's change."""
    integration(cli, project)
    git(project, "switch", "-q", "-c", "feature-x")
    (project / "a.txt").write_text("older\n", encoding="utf-8")
    git(project, "commit", "-qam", "feat: older work")
    tip = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "dev")
    code, begun, _ = cli(project, "begin", "t1", "--session", "h1", "--ask", "Do t1.", "--branch", "feature-x", env=HOST)
    assert (code, begun["base_sha"], begun["branch"]) == (0, tip, "feature-x"), begun


def test_begin_says_which_commits_of_the_branch_it_was_called_on_the_run_does_not_hold(cli, project):
    """t1 is open on the user's branch and the user commits there by hand: t2 starts where t1 did, and says so."""
    integration(cli, project)
    git(project, "switch", "-q", "-c", "feature-x")
    base = fast_lane(cli, project, "t1")["base_sha"]
    (project / "a.txt").write_text("by hand\n", encoding="utf-8")
    git(project, "commit", "-qam", "feat: by hand")
    begun = fast_lane(cli, project, "t2")
    assert (begun["base_sha"], begun["left_behind"]) == (base, {"branch": "feature-x", "commits": 1})
    assert "left_behind" not in fast_lane(cli, project, "t3")


def test_a_shared_branch_with_a_change_of_its_own_is_worked_on_as_it_is(cli, project, tmp_path):
    integration(cli, project)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "commit", "-q", "--allow-empty", "-m", "newer")
    git(project, "push", "-q", "-u", "origin", "dev")
    git(project, "reset", "-q", "--hard", "HEAD~1")
    (project / "a.txt").write_text("the director's\n", encoding="utf-8")
    assert fast_lane(cli, project, "t1")["base_sha"] == git(project, "rev-parse", "dev")
    assert (project / "a.txt").read_text(encoding="utf-8") == "the director's\n"


def rule(cli, project: Path, text: str, *supersedes: str) -> None:
    assert cli(project, "intent", "append", "--type", "decision", "--text", text, *supersedes)[0] == 0


def test_a_rule_no_commit_has_is_no_change_of_the_shared_branch(cli, project, tmp_path):
    """The director states a rule on a shared branch that is behind; the next run still starts from the remote's tip, with the rule."""
    integration(cli, project)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "commit", "-q", "--allow-empty", "-m", "newer")
    git(project, "push", "-q", "-u", "origin", "dev")
    newer = git(project, "rev-parse", "HEAD")
    git(project, "reset", "-q", "--hard", "HEAD~1")
    rule(cli, project, "Prices are whole numbers")
    assert fast_lane(cli, project, "t1")["base_sha"] == newer
    assert [entry["text"] for entry in cli(project, "intent", "show")[1]["active"]] == ["Prices are whole numbers"]


def logs_grown_apart(cli, project: Path) -> None:
    """On factory/t1 with rules that no commit has, while dev holds t1's work, a rule of its own and another a.txt."""
    integration(cli, project)
    done(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    rule(cli, project, "Prices are whole numbers")
    (project / "a.txt").write_text("2\n", encoding="utf-8")
    git(project, "add", ".factory/intent", "a.txt")
    git(project, "commit", "-qm", "chore: a rule and a change")
    git(project, "switch", "-q", "factory/t1")
    rule(cli, project, "A dozen costs five percent less")
    rule(cli, project, "A dozen costs eight percent less", "--supersedes", "I1")
    rule(cli, project, "Prices are whole numbers")


def test_rules_no_commit_has_go_along_where_the_log_has_grown_too(cli, project):
    """git refuses such a switch, and no session may commit, stash or edit the log. The ids that are taken there move on, and a
    rule that is in force there already is not repeated."""
    logs_grown_apart(cli, project)
    assert fast_lane(cli, project, "t2")["base_sha"] == git(project, "rev-parse", "dev")
    active = cli(project, "intent", "show")[1]["active"]
    assert [(entry["id"], entry["text"], entry["supersedes"]) for entry in active] == [
        ("I1", "Prices are whole numbers", []), ("I3", "A dozen costs eight percent less", ["I2"])]
    assert "**I3**" in (project / ".factory" / "intent" / "INTENT.md").read_text(encoding="utf-8")


def test_a_rule_that_travels_keeps_what_it_supersedes(cli, project):
    """The log on the way lacks the rule it replaced, so there it supersedes nothing. Back where that rule is, it supersedes
    it again: else the rule the director took back would be in force beside the one that replaced it."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    rule(cli, project, "Indent with tabs")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "chore(factory): record ticket t1")
    rule(cli, project, "Indent with spaces", "--supersedes", "I1")

    def in_force() -> list:
        return [(entry["id"], entry["text"], entry["supersedes"]) for entry in cli(project, "intent", "show")[1]["active"]]

    assert fast_lane(cli, project, "t2")["branch"] == "factory/t2" and in_force() == [("I1", "Indent with spaces", [])]
    assert fast_lane(cli, project, "t1")["branch"] == "factory/t1" and in_force() == [("I2", "Indent with spaces", ["I1"])]


def test_a_switch_that_something_else_stops_leaves_the_rules_as_they_were(cli, project):
    logs_grown_apart(cli, project)
    git(project, "switch", "-q", "-c", "feat/x")  # no run's branch: on one, begin refuses a loose file before it switches
    (project / "a.txt").write_text("the director's\n", encoding="utf-8")

    def seen() -> list:
        folder = project / ".factory" / "intent"
        return [git(project, "status", "--porcelain", "--", folder.as_posix())] + [path.read_bytes() for path in sorted(folder.iterdir())]

    before = seen()
    place = ("--branch", "factory/t2", "--base-sha", git(project, "rev-parse", "dev"))
    code, data, _ = cli(project, "begin", "t2", "--session", "h1", "--ask", "Do t2.", *place, env=HOST)
    assert (code, data["error"]["code"]) == (1, "git_failed") and "a.txt" in data["error"]["message"]
    assert "log.jsonl" not in data["error"]["message"]
    assert seen() == before and git(project, "branch", "--show-current") == "feat/x"


def test_the_report_names_the_branch_and_the_unmerged_work_it_holds(cli, project):
    integration(cli, project)
    one = done(cli, project, "t1")["report"]
    two = done(cli, project, "t2")["report"]
    assert "The work is on branch factory/t1, not merged into dev." in one["summary"]
    assert "on branch factory/t2, not merged into dev; that branch also holds t1, not merged either." in two["summary"]
    assert two["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]


def test_the_report_names_the_branch_a_pull_request_goes_into(cli, project, tmp_path):
    """Most projects have no integration branch on the remote: the pull request then goes into the default one."""
    integration(cli, project)
    assert done(cli, project, "t1")["report"]["into"] is None  # no remote, so no pull request
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "dev:main")
    git(project, "fetch", "-q", "origin")
    assert done(cli, project, "t2")["report"]["into"] == "main"
    git(project, "push", "-q", "origin", "dev:dev")
    git(project, "update-ref", "-d", "refs/remotes/origin/dev")  # made there since the last fetch
    assert done(cli, project, "t3")["report"]["into"] == "dev"
    git(project, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    assert done(cli, project, "t4")["report"]["into"] == "dev"  # no answer: what the last fetch knew, t3's seal


def test_a_shipped_example_that_is_red_without_the_change_does_not_block_it(cli, project):
    integration(cli, project)
    done(cli, project, "t1", example=True)
    git(project, "switch", "-q", "dev")  # the director goes back to dev, where t1's work is not
    run = done(cli, project, "t2")
    checks = {entry["check"]: entry for entry in run["verified"]["evidence"]}
    red = checks["regress t1/examples/accept-it.sh"]
    assert red["result"] == "inconclusive"
    assert "fails without this change too" in red["detail"]


def test_a_shipped_example_the_change_breaks_still_fails_it(cli, project):
    integration(cli, project)
    done(cli, project, "t1", example=True)
    fast_lane(cli, project, "t2")
    (project / "t1.txt").write_text("broken\n", encoding="utf-8")
    git(project, "commit", "-qam", "feat: t2")
    code, data, _ = cli(project, "verify", "t2", "--session", "h1", "--timeout", "30", env=HOST)
    assert code == 0, data
    assert data["verdict"] == "fail"
    assert {e["check"]: e["result"] for e in data["evidence"]}["regress t1/examples/accept-it.sh"] == "fail"


def teammate(cli, project: Path, tmp_path: Path, fetched: bool = True) -> tuple[Path, str]:
    """(a clone on dev, the tip of factory/t3): another checkout pushed work for t3, of which the clone has no run record.
    fetched: the clone has seen that branch; else it was pushed after the clone was made."""
    integration(cli, project)
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "dev")
    there = tmp_path / "clone"
    if not fetched:
        git(tmp_path, "clone", "-q", "-b", "dev", "origin.git", str(there))
    git(project, "switch", "-q", "-c", "factory/t3")
    (project / "fee.txt").write_text("fee\n", encoding="utf-8")
    git(project, "add", "fee.txt")
    git(project, "commit", "-qm", "feat: fee")
    git(project, "push", "-q", "origin", "factory/t3")
    if fetched:
        git(tmp_path, "clone", "-q", "-b", "dev", "origin.git", str(there))
    git(there, "config", "user.name", "C")
    git(there, "config", "user.email", "c@example.com")
    return there, git(project, "rev-parse", "factory/t3")


@pytest.mark.parametrize("fetched", [True, False], ids=["fetched", "pushed since the clone"])
def test_a_new_run_goes_on_from_its_tickets_branch_on_the_remote_and_says_so(cli, project, tmp_path, fetched: bool):
    """A second branch of the same name, cut from dev, could never be pushed without force. The run goes on from the
    remote's branch, begin says what was there before it, and what it adds can be pushed."""
    clone, tip = teammate(cli, project, tmp_path, fetched)
    begun = fast_lane(cli, clone, "t3")
    assert (begun["branch"], begun["base_sha"], git(clone, "rev-parse", "HEAD")) == ("factory/t3", tip, tip)
    assert begun["goes_on_from"] == {"branch": "origin/factory/t3", "commits": 1} and (clone / "fee.txt").is_file()
    git(clone, "commit", "-q", "--allow-empty", "-m", "feat: cents")
    git(clone, "push", "-q", "origin", "HEAD:refs/heads/factory/t3")


def test_a_branch_on_the_remote_that_holds_nothing_new_changes_nothing(cli, project, tmp_path):
    """The usual leftover: the branch was merged and never deleted on the server. A run cut from dev is ahead of it, so
    its push is a fast-forward and begin has nothing to say."""
    clone, tip = teammate(cli, project, tmp_path)
    git(clone, "merge", "-q", "--no-ff", "-m", "merge t3", "origin/factory/t3")
    git(clone, "push", "-q", "origin", "dev")
    begun = fast_lane(cli, clone, "t3")
    assert (begun["branch"], begun["base_sha"]) == ("factory/t3", git(clone, "rev-parse", "dev")) and "goes_on_from" not in begun


def test_the_lane_a_refusal_names_for_such_a_ticket_is_cut_from_the_remotes_branch_too(cli, project, tmp_path):
    """One function says where a run begins, so the lane that begin names when the checkout is in use holds that work."""
    from factory_cli import runs
    from factory_cli.common import Context

    clone, tip = teammate(cli, project, tmp_path)
    step = runs.lane_step(Context(project=clone, plugin_root=PLUGIN), "t3", "h1")
    assert f"worktree add --detach {clone.resolve()}.lanes/t3 {tip}" in step

"""Which branch a repository starts from, and which one finished work goes into, in a project that has only the one.

Most projects have main, master or develop and no integration branch. setup, begin, seal, the lane a refusal names,
preflight, the guard and landing name the same branch there, and the kernel merges nothing into it on its own.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
from conftest import git
from test_authority import grant
from test_authority_grants import guard
from test_branch_state import done, fast_lane
from test_first_run import APP, TEST, begin, change_and_finish, repository, set_up
from test_land import finish, integration, start
from test_land_remote import GREEN, calls, fake_gh, merges


ALONE = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "s"}
A, B = {"CLAUDE_CODE_SESSION_ID": "host-a"}, {"CLAUDE_CODE_SESSION_ID": "host-b"}


def roomy(project: Path) -> None:
    """The director's own line: preflight passes however full this machine's disk is."""
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text(encoding="utf-8") + "\n[autopilot]\nmin_free_gb = 0\n", encoding="utf-8")
    git(project, "commit", "-q", "-m", "chore: no disk probe", "--", ".factory/overrides.toml")


def default_branch(cli, project: Path) -> str:
    return cli(project, "config", "get", "run.default_branch")[1]["value"]


def server(project: Path, *branches: str) -> Path:
    """A bare origin, added by hand, that holds the named branches."""
    bare = project.parent / "origin.git"
    git(project.parent, "init", "-q", "--bare", "-b", branches[0], str(bare))
    git(project, "remote", "add", "origin", str(bare))
    git(project, "push", "-q", "origin", *branches)
    return bare


def test_the_only_remote_is_read_whatever_it_is_called(cli, tmp_path: Path):
    """A clone whose one remote is named upstream: its main is the shared branch, and the next run starts from its tip."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    git(tmp_path, "init", "-q", "--bare", "-b", "main", "upstream.git")
    git(project, "remote", "add", "upstream", str(tmp_path / "upstream.git"))
    git(project, "commit", "-q", "--allow-empty", "-m", "newer")
    git(project, "push", "-q", "upstream", "main")
    newer = git(project, "rev-parse", "HEAD")
    git(project, "reset", "-q", "--hard", "HEAD~1")
    git(project, "update-ref", "-d", "refs/remotes/upstream/main")  # begin asks the remote itself
    assert begin(cli, project)[1]["base_sha"] == newer


@pytest.mark.parametrize("prune", [("--prune",), ()])
def test_a_branch_renamed_on_the_server_is_not_taken_for_the_trunk(cli, tmp_path: Path, prune: tuple):
    """origin/HEAD of a clone keeps the old name until somebody sets it again."""
    bare = server(repository(tmp_path / "old", "master"), "master")
    git(tmp_path, "clone", "-q", str(bare), "p")
    git(bare, "branch", "-m", "master", "main")
    project = tmp_path / "p"
    git(project, "config", "user.email", "test@example.com")
    git(project, "config", "user.name", "Test")
    git(project, "branch", "-m", "master", "main")
    git(project, "fetch", "-q", *prune, "origin")
    set_up(cli, project)
    assert default_branch(cli, project) == "main"
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    git(project, "switch", "-q", "main")
    assert "'main'" in guard(cli, project, "git commit -m x") and "'main'" in guard(cli, project, "git push")


def test_setup_on_a_feature_branch_records_the_branch_the_server_starts_from(cli, tmp_path: Path):
    """A remote that was added by hand has no origin/HEAD here, and with several branches only the server can tell."""
    project = repository(tmp_path / "p", "develop")
    git(project, "branch", "release")
    git(project, "switch", "-q", "-c", "feat/login")
    server(project, "develop", "release", "feat/login")
    set_up(cli, project)
    assert default_branch(cli, project) == "develop"
    assert "'develop'" in guard(cli, project, "git push origin feat/login:develop")
    assert guard(cli, project, "git push origin feat/login") is None


def test_the_only_branch_of_the_remote_is_the_trunk_also_where_the_record_is_not(cli, tmp_path: Path):
    """The set-up is committed on a feature branch, so the tree of develop does not hold it yet. The server names no start:
    git init --bare says main, and only develop was pushed."""
    project = repository(tmp_path / "p", "develop")
    git(project, "switch", "-q", "-c", "feat/login")
    git(tmp_path, "init", "-q", "--bare", "-b", "main", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "develop", "develop:factory/t0")
    set_up(cli, project)
    assert default_branch(cli, project) == "develop"
    git(project, "switch", "-q", "develop")
    assert not (project / ".factory" / "overrides.toml").exists()
    assert "'develop'" in guard(cli, project, "git commit -m x")
    assert "'develop'" in guard(cli, project, "git push origin develop")


def test_setup_takes_the_branch_checked_out_where_no_other_answer_exists_and_says_so(cli, tmp_path: Path):
    """The server names a branch it does not have, and holds two. setup recorded nothing then, so the guard protected main,
    which exists nowhere."""
    project = repository(tmp_path / "p", "develop")
    git(tmp_path, "init", "-q", "--bare", "-b", "main", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(project, "push", "-q", "origin", "develop", "develop:feat/login")
    said = cli(project, "setup")[1]["trunk"]
    assert said["branch"] == "develop" and "'develop'" in said["note"] and "default_branch" in said["note"]
    set_up(cli, project)
    assert default_branch(cli, project) == "develop" and cli(project, "doctor")[1]["healthy"]
    assert "'develop'" in guard(cli, project, "git commit -m x")
    assert "'develop'" in guard(cli, project, "git merge origin/feat/login", env=ALONE)


def test_setup_says_when_no_branch_is_protected(cli, tmp_path: Path, monkeypatch):
    project = repository(tmp_path / "p", "develop")
    git(project, "switch", "-q", "--detach")
    said = cli(project, "setup")[1]["trunk"]
    assert said["branch"] is None and "No branch is protected" in said["note"] and "default_branch" in said["note"]
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    (tmp_path / "plain").mkdir()
    assert "not a git repository" in cli(tmp_path / "plain", "setup")[1]["trunk"]["note"]


def test_doctor_reports_a_recorded_trunk_that_exists_nowhere(cli, tmp_path: Path):
    """Here, on the server and as the branch of a first commit are places enough; a server that does not answer is no proof."""
    project = repository(tmp_path / "p", "develop")
    set_up(cli, project)
    git(project, "branch", "-m", "develop", "trunk")
    fault = cli(project, "doctor")[1]["faults"][0]
    assert fault["code"] == "missing_trunk" and "'develop'" in fault["message"] and "default_branch" in fault["message"]
    bare = server(project, "trunk")
    assert [found["code"] for found in cli(project, "doctor")[1]["faults"]] == ["missing_trunk"]
    git(bare, "branch", "develop", "trunk")
    assert cli(project, "doctor")[1]["healthy"]
    git(project, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    assert cli(project, "doctor")[1]["healthy"]


def test_the_old_name_of_a_trunk_the_server_renamed_is_no_branch_to_work_on(cli, tmp_path: Path):
    bare = server(repository(tmp_path / "old", "master"), "master")
    git(tmp_path, "clone", "-q", str(bare), "p")
    git(bare, "branch", "-m", "master", "main")
    project = tmp_path / "p"
    git(project, "config", "user.email", "test@example.com")
    git(project, "config", "user.name", "Test")
    git(project, "fetch", "-q", "--prune", "origin")
    set_up(cli, project)
    assert default_branch(cli, project) == "main"
    assert "'master'" in guard(cli, project, "git commit -m x")
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    assert change_and_finish(cli, project)["report"]["into"] == "main"


def test_checks_recorded_before_setup_do_not_lose_the_default_branch(cli, tmp_path: Path):
    """set-checks creates overrides.toml then, and setup leaves a file that is there alone."""
    project = repository(tmp_path / "p", "trunk")
    assert cli(project, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    assert set_up(cli, project)["branch"] == "trunk"
    assert default_branch(cli, project) == "trunk"
    assert "'trunk'" in guard(cli, project, "git commit -m x")


def unrecorded(cli, path: Path, branch: str) -> Path:
    """A project whose overrides.toml names no default branch, as an older setup left it."""
    project = repository(path, branch)
    set_up(cli, project)
    overrides = project / ".factory" / "overrides.toml"
    text = overrides.read_text(encoding="utf-8")
    overrides.write_text(text[:text.index("[run]")] + text[text.index("[checks]", text.index("[run]")):], encoding="utf-8")
    git(project, "commit", "-q", "-am", "no record")
    assert default_branch(cli, project) == "main"
    return project


def test_a_project_set_up_before_the_record_is_protected_too(cli, tmp_path: Path):
    project = unrecorded(cli, tmp_path / "p", "master")
    assert "'master'" in guard(cli, project, "git commit -m x")
    assert "'master'" in guard(cli, project, "git push origin HEAD:master")
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    assert guard(cli, project, "git commit -m x") is None


def test_begin_works_on_a_branch_of_its_own_where_nothing_tells_the_trunk(cli, tmp_path: Path):
    project = unrecorded(cli, tmp_path / "p", "trunk")
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    assert change_and_finish(cli, project)["report"]["summary"].count("not merged.") == 1


def test_work_merged_into_master_is_not_called_unmerged(cli, tmp_path: Path):
    project = unrecorded(cli, tmp_path / "p", "master")
    assert begin(cli, project)[0] == 0
    assert "not merged into master." in change_and_finish(cli, project)["report"]["summary"]
    git(project, "switch", "-q", "master")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    code, data, _ = cli(project, "begin", "t2", "--session", "s", "--ask", "fix the greeting again")
    assert (code, data["base_sha"], data.get("builds_on")) == (0, git(project, "rev-parse", "master"), None), data


def test_a_runs_own_branch_is_not_taken_for_the_trunk(cli, tmp_path: Path):
    """What strike names must run: the rework goes on the run's own branch."""
    project = repository(tmp_path / "p", "develop")
    set_up(cli, project)
    server(project, "develop")
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    assert cli(project, "assume", "t1", "--session", "s", "--text", "Every greeting says hello")[0] == 0
    sealed = change_and_finish(cli, project)
    assert sealed["report"]["into"] == "develop"
    for phase in ("report", "done"):
        assert cli(project, "run", "advance", "t1", phase, "--session", "s")[0] == 0
    code, struck, _ = cli(project, "strike", "t1", "1", "--session", "s", stdin="Only the first one says hello\n")
    assert code == 0 and struck["next_step"] == "factory begin t1-fix-1 --session s", struck
    code, begun, _ = cli(project, *struck["next_step"].split()[1:])
    assert (code, begun.get("branch")) == (0, "factory/t1"), begun


def test_a_dev_branch_the_server_lacks_is_not_where_finished_work_goes(cli, project: Path, tmp_path: Path):
    """The pull request goes into main, so main is also what the work is not merged into, and what the next run starts from."""
    integration(cli, project)
    server(project, "main")
    report = done(cli, project, "t1")["report"]
    assert report["into"] == "main" and "not merged into main." in report["summary"]
    git(project, "push", "-q", "origin", "factory/t1")
    git(tmp_path, "clone", "-q", "-b", "main", "origin.git", "server")
    merged = tmp_path / "server"
    git(merged, "-c", "user.name=S", "-c", "user.email=s@example.com", "merge", "-q", "--no-ff", "-m", "merge t1", "origin/factory/t1")
    git(merged, "push", "-q", "origin", "main")
    begun = fast_lane(cli, project, "t2")
    assert (begun["base_sha"], begun.get("builds_on")) == (git(merged, "rev-parse", "HEAD"), None)


def test_the_next_unattended_run_does_not_start_where_the_set_up_is_missing(cli, tmp_path: Path):
    """dev on the server is older than the commit of setup's files. A second ticket cut from it, to keep the pull requests
    apart, lost the config, the lint gate and the settings, and no third one could begin. It starts where the first did."""
    project = repository(tmp_path / "p", "main")
    bare = server(project, "main")
    git(project, "push", "-q", "origin", "main:dev")
    set_up(cli, project)
    roomy(project)
    git(project, "push", "-q", "origin", "main")
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    first = begin(cli, project, ALONE)[1]
    (project / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (project / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    git(project, "commit", "-q", "-am", "fix: say hello")
    assert cli(project, "verify", "t1", "--session", "s", env=ALONE)[1]["verdict"] == "pass"
    assert cli(project, "seal", "t1", "--session", "s", env=ALONE)[1]["report"]["into"] == "dev"
    code, second, _ = cli(project, "begin", "t2", "--session", "s", "--ask", "fix the greeting again", env=ALONE)
    assert (code, second["base_sha"]) == (0, first["base_sha"]), second
    assert first["base_sha"] != git(bare, "rev-parse", "dev")
    assert cli(project, "config", "get", "checks.test")[1]["value"] and cli(project, "doctor")[1]["healthy"]


def test_begin_does_not_move_to_a_commit_without_the_set_up(cli, tmp_path: Path):
    """It refuses before it switches, and says healthy only of a tree that holds setup's files."""
    project = repository(tmp_path / "p", "main")
    before = git(project, "rev-parse", "HEAD")
    set_up(cli, project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s", "--ask", "fix the greeting", "--base-sha", before)
    assert (code, data["error"]["code"]) == (1, "base_without_setup") and ".factory/installed.json" in data["error"]["message"]
    assert git(project, "branch", "--show-current") == "main" and cli(project, "run", "show", "t1")[0] == 1


def say_hello(cli, where: Path, ticket: str, env: dict) -> None:
    """The change of test_first_run, committed and verified in where by the session of env."""
    (where / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (where / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    git(where, "commit", "-q", "-am", "fix: say hello")
    data = cli(where, "verify", ticket, "--session", env["CLAUDE_CODE_SESSION_ID"], env=env)[1]
    assert data["verdict"] == "pass", data


def second_lane(cli, project: Path) -> Path:
    """Session a works t1 in the checkout, so session b opens the lane the refusal names and verifies t2 there."""
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting", env=A)[0] == 0
    asked = ("begin", "t2", "--session", "host-b", "--ask", "fix the greeting so that it says hello")
    code, data, _ = cli(project, *asked, env=B)
    assert (code, data["error"]["code"]) == (1, "checkout_in_use"), data
    command = re.search(r"`(git -C [^`]+)`", data["error"]["message"]).group(1)
    assert subprocess.run(command, shell=True, capture_output=True, text=True).returncode == 0, command
    lane = project.parent / f"{project.name}.lanes" / "t2"
    assert cli(lane, *asked, env=B)[0] == 0
    say_hello(cli, lane, "t2", B)
    return lane


def test_a_lane_ends_without_a_merge_where_main_is_the_only_branch(cli, tmp_path: Path):
    """The lane the refusal names is cut from a branch that exists. The kernel merges nothing into main on its own, so seal
    ends the run there as in the main checkout, and land says so instead of asking for a checkout of dev."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    main = git(project, "rev-parse", "main")
    lane = second_lane(cli, project)
    code, data, _ = cli(lane, "land", "t2", "--session", "host-b", env=B)
    assert (code, data["error"]["code"]) == (1, "no_integration_branch") and "factory seal t2" in data["error"]["message"]
    code, sealed, _ = cli(lane, "seal", "t2", "--session", "host-b", env=B)
    assert (code, sealed["phase"], sealed["integrated"]) == (0, "done", False), sealed
    assert "on branch factory/t2, not merged into main." in sealed["report"]["summary"]
    assert git(project, "rev-parse", "main") == main
    assert cli(project, "next", "--session", "host-b", env=B)[1]["ticket"] is None


def test_land_merges_into_main_once_the_director_names_it(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    (project / ".factory" / "authority.toml").write_text('[run]\nintegration_branch = "main"\n', encoding="utf-8")
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "main")
    assert cli(lane, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting so that it says hello", env=A)[0] == 0
    say_hello(cli, lane, "t1", A)
    code, sealed, _ = cli(lane, "seal", "t1", "--session", "host-a", env=A)
    assert (code, sealed["phase"], sealed["integrated"], sealed["land"]["into"]) == (0, "done", True, "main"), sealed
    assert git(project, "log", "-1", "--format=%s", "main").startswith("Merge factory/t1")


def test_a_worktree_of_main_lets_a_lane_land_while_another_session_holds_the_checkout(cli, tmp_path: Path):
    """What no_integration_checkout names must work: the main checkout is on the other session's branch."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    lane = second_lane(cli, project)
    (project / ".factory" / "authority.toml").write_text('[run]\nintegration_branch = "main"\n', encoding="utf-8")
    code, data, _ = cli(lane, "seal", "t2", "--session", "host-b", env=B)
    assert (code, data["error"]["code"]) == (1, "no_integration_checkout") and "git worktree add" in data["error"]["message"]
    git(project, "worktree", "add", "-q", str(tmp_path / "trunk"), "main")
    code, sealed, _ = cli(lane, "seal", "t2", "--session", "host-b", env=B)
    assert (code, sealed["phase"], sealed["integrated"]) == (0, "done", True), sealed
    assert git(project, "branch", "--show-current") == "factory/t1"


def test_an_unreadable_directors_file_does_not_end_a_lane_without_landing(cli, project: Path):
    """Which branch the kernel merges into is unknown then, so neither seal nor the gate takes the run for one that needs
    no landing."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    (project / ".factory" / "authority.toml").write_text("[run\n", encoding="utf-8")
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1")
    assert (code, data["error"]["code"]) == (1, "corrupt_grants"), data
    assert cli(lane, "run", "advance", "t1", "report", "--session", "t1")[0] == 1


def test_begin_does_not_switch_to_a_branch_without_the_set_up(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    git(project, "branch", "feat/old")
    set_up(cli, project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s", "--ask", "fix the greeting", "--branch", "feat/old")
    assert (code, data["error"]["code"]) == (1, "base_without_setup"), data
    assert git(project, "branch", "--show-current") == "main"


def test_preflight_smokes_the_trunk_and_not_the_run_that_is_checked_out(cli, tmp_path: Path):
    """A run that parked with a red commit leaves its branch checked out. main is green, so the next ticket may begin."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    roomy(project)
    server(project, "main")
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    assert begin(cli, project, ALONE)[0] == 0
    (project / "test_red.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    git(project, "add", "test_red.py")
    git(project, "commit", "-q", "-m", "test: reproduce it")
    data = cli(project, "preflight", env=ALONE)[1]
    assert (data["ok"], data["base_sha"]) == (True, git(project, "rev-parse", "main")), data


def test_unattended_only_land_changes_the_branch_finished_work_goes_into(cli, tmp_path: Path):
    """main stands in for the integration branch that is not there. A dev that is only here stays protected beside it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    for command in ("git merge factory/t1", "git cherry-pick factory/t1", "git branch -f main factory/t1"):
        said = guard(cli, project, command, env=ALONE)
        assert "'main'" in said and "factory seal" in said and "then run factory land." not in said, command
    assert guard(cli, project, "git branch -f factory/t2 factory/t1", env=ALONE) is None
    server(project, "main")
    git(project, "switch", "-q", "-c", "dev")
    assert "'dev'" in guard(cli, project, "git merge factory/t1", env=ALONE)
    assert "'main'" in guard(cli, project, "git branch -f main factory/t1", env=ALONE)


def test_a_pull_request_into_main_waits_for_a_person_also_with_the_grant(cli, tmp_path: Path):
    """land --remote opens the pull request into the branch the repository starts from and stops at merge-ready."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    roomy(project)
    server(project, "main")
    grant(project)
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    assert begin(cli, project, ALONE)[0] == 0
    say_hello(cli, project, "t1", ALONE)
    assert cli(project, "seal", "t1", "--session", "s", env=ALONE)[1]["phase"] == "integrate"
    env = {**ALONE, **fake_gh(tmp_path, git(project, "rev-parse", "HEAD"), GREEN)}
    code, data, _ = cli(project, "land", "t1", "--session", "s", "--remote", env=env)
    assert (code, data["merge_ready"], data["landed"], data["into"]) == (0, True, False, "main"), data
    create = next(args for args in calls(tmp_path) if args[:2] == ["pr", "create"])
    assert create[create.index("--base") + 1] == "main" and merges(tmp_path) == []
    assert cli(project, "next", "--session", "s", env=env)[1]["ticket"] is None  # not named again: a person merges it


def test_the_note_of_a_verified_run_in_the_main_checkout_names_seal(cli, tmp_path: Path):
    """land refuses there; seal is the step that ends the run."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting so that it says hello", env=A)[0] == 0
    say_hello(cli, project, "t1", A)
    event = {"session_id": "host-a", "cwd": str(project), "hook_event_name": "SessionStart", "source": "resume"}
    text = cli(project, "status", "--hook", stdin=json.dumps(event), env=A)[1]["hookSpecificOutput"]["additionalContext"]
    assert "next: factory seal t1 --session host-a." in text, text

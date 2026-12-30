"""The first run after setup, as a stranger meets it: on main, on master, on a trunk with another name, and in a
repository with no commit yet. It must reach done without a question to a person."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git
from test_authority import UNATTENDED

APP = 'def greet(name):\n    return "hi " + name\n'
TEST = 'from app import greet\n\n\ndef test_greet():\n    assert greet("a") == "%s a"\n'
OWN = [".claude/settings.json", ".factory/.gitignore", ".factory/installed.json", ".factory/intent/log.jsonl",
       ".factory/overrides.toml"]


def repository(path: Path, branch: str, commit: bool = True) -> Path:
    path.mkdir()
    git(path, "init", "-q", "-b", branch)
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "Test")
    (path / "app.py").write_text(APP, encoding="utf-8")
    (path / "conftest.py").write_text("", encoding="utf-8")
    (path / "test_app.py").write_text(TEST % "hi", encoding="utf-8")
    (path / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    if commit:
        git(path, "add", "-A")
        git(path, "commit", "-q", "-m", "init")
    return path


def set_up(cli, project: Path) -> dict:
    """What factory:setup does: install, record the test command, install again, commit."""
    assert cli(project, "setup")[0] == 0
    assert cli(project, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    code, data, _ = cli(project, "setup", "--commit")
    assert code == 0, data
    return data["committed"]


def begin(cli, project: Path, env: dict | None = None):
    return cli(project, "begin", "t1", "--session", "s", "--ask", "fix the greeting so that it says hello", env=env)[:2]


def change_and_finish(cli, project: Path) -> dict:
    (project / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (project / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    git(project, "add", "app.py", "test_app.py", "conftest.py", ".gitignore")  # all of it: seal reports what the branch holds
    git(project, "commit", "-q", "-m", "fix: say hello")
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert (code, data["verdict"]) == (0, "pass"), data["brief"]
    return cli(project, "seal", "t1", "--session", "s")[1]


def test_a_rule_recorded_in_one_ticket_is_in_front_of_the_next(cli, tmp_path: Path):
    """factory:start, step 2: the director says a rule in passing, and the next session reads it before its first edit."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    rule = "Greetings are always lower case."
    assert cli(project, "intent", "append", "--type", "decision", "--source", "prompt", stdin=rule + "\n")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    code, data, _ = cli(project, "begin", "t2", "--session", "s2", "--ask", "add a farewell")
    assert code == 0, data
    assert rule in (project / ".factory" / "intent" / "INTENT.md").read_text(encoding="utf-8")
    assert "INTENT.md" in cli(project, "status")[1]["line"]


@pytest.mark.parametrize("branch", ["main", "master", "trunk"])
def test_the_first_run_reaches_done_on_a_branch_of_its_own(cli, tmp_path: Path, branch: str):
    project = repository(tmp_path / "p", branch)
    assert set_up(cli, project) == {"branch": branch, "files": OWN, "sha": git(project, "rev-parse", "HEAD")}
    code, data = begin(cli, project)
    assert (code, data["branch"]) == (0, "factory/t1"), data
    assert change_and_finish(cli, project)["phase"] == "done"
    assert git(project, "log", "--format=%s", branch).splitlines() == ["chore(factory): set up", "init"]


def test_setups_commit_is_the_first_one_only_in_an_empty_repository(cli, tmp_path: Path):
    project = tmp_path / "p"
    project.mkdir()
    git(project, "init", "-q", "-b", "main")
    git(project, "config", "user.email", "test@example.com")
    git(project, "config", "user.name", "Test")
    assert cli(project, "setup")[0] == 0
    code, data = begin(cli, project)
    assert (code, data["error"]["code"]) == (1, "no_commit") and "factory setup --commit" in data["error"]["message"]
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["committed"]["files"]) == (0, OWN), data
    assert begin(cli, project)[1]["branch"] == "factory/t1"


def test_code_that_lies_beside_a_commit_of_the_readme_alone_is_committed_before_the_first_run(cli, tmp_path: Path):
    """A hosting site makes the first commit from a README. The code beside it is in no commit, so it would all count as
    the first run's change, and an old test, red where the base has no code, as the proof of a wrong function."""
    project = repository(tmp_path / "p", "main", commit=False)
    (project / "README.md").write_text("# p\n", encoding="utf-8")
    git(project, "add", "README.md", ".gitignore")
    git(project, "commit", "-q", "-m", "Initial commit")
    assert cli(project, "setup")[0] == 0
    for command in (("begin", "t1", "--session", "s", "--ask", "fix the greeting"), ("setup", "--commit")):
        code, data, _ = cli(project, *command)
        said = data["error"]["message"]
        assert (code, data["error"]["code"]) == (1, "no_commit") and "app.py, conftest.py, test_app.py" in said and "git commit" in said
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "the project as it is")
    assert begin(cli, project)[1]["branch"] == "factory/t1"


def test_a_project_without_code_begins_beside_a_note_that_no_commit_holds(cli, project: Path):
    (project / "notes.txt").write_text("call back\n", encoding="utf-8")
    for args in (("setup",), ("setup", "--commit")):
        assert cli(project, *args)[0] == 0
    assert begin(cli, project)[0] == 0


def test_code_that_no_commit_holds_is_committed_before_the_first_run(cli, tmp_path: Path):
    """As the first commit, setup's own would leave the project out: all of it would count as the first run's change, and
    an old test as the proof of a new function. The director commits the project as it is, and the run then finishes."""
    project = repository(tmp_path / "p", "main", commit=False)
    assert cli(project, "setup")[0] == 0
    for command in (("begin", "t1", "--session", "s", "--ask", "fix the greeting"), ("setup", "--commit")):
        code, data, _ = cli(project, *command)
        said = data["error"]["message"]
        assert (code, data["error"]["code"]) == (1, "no_commit") and "app.py" in said and "git commit" in said, data
        assert "setup --commit" not in said and ".factory/" not in said and ".claude/" not in said
    assert not git(project, "rev-list", "--all")
    assert cli(project, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    assert cli(project, "setup")[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "the project as it is")
    assert begin(cli, project)[1]["branch"] == "factory/t1"
    assert change_and_finish(cli, project)["phase"] == "done"


def test_a_folder_without_git_is_told_so(cli, tmp_path: Path, monkeypatch):
    """setup --commit answered with no files and no error there, and begin named it again."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    project = tmp_path / "p"
    project.mkdir()
    assert cli(project, "setup")[0] == 0
    for command in (("begin", "t1", "--session", "s", "--ask", "fix the greeting"), ("setup", "--commit")):
        code, data, _ = cli(project, *command)
        assert (code, data["error"]["code"]) == (1, "no_repository") and "git init" in data["error"]["message"], data


def test_a_repository_git_refuses_is_not_called_none(cli, tmp_path: Path, monkeypatch):
    """A folder of another user, as in a container: git says what to do about it, and git init is not it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    for config in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):  # a build machine may trust every folder in the one of the system
        monkeypatch.setenv(config, "/dev/null")
    for command in (("begin", "t1", "--session", "s", "--ask", "fix the greeting"), ("setup", "--commit")):
        code, data, _ = cli(project, *command)
        said = data["error"]["message"]
        assert (code, data["error"]["code"]) == (1, "git_failed") and "safe.directory" in said and "git init" not in said, data


def own_settings(cli, project: Path) -> None:
    """Settings of the director's own, not committed, and setup run over them."""
    (project / ".claude").mkdir()
    (project / ".claude" / "settings.json").write_text(json.dumps({"env": {"A": "1"}}), encoding="utf-8")
    assert cli(project, "setup")[0] == 0


def test_once_the_director_committed_the_settings_setup_commits_the_rest(cli, tmp_path: Path):
    """The committed file holds setup's entries too. That made setup refuse it again, and begin sent back to setup."""
    project = repository(tmp_path / "p", "main")
    own_settings(cli, project)
    assert cli(project, "setup", "--commit")[1]["error"]["code"] == "not_setups"
    git(project, "add", ".claude/settings.json")
    git(project, "commit", "-q", "-m", "my settings")
    assert set_up(cli, project)["files"] == OWN  # the settings again: set-checks made setup add to them, and only that
    assert begin(cli, project)[0] == 0


def test_settings_that_git_ignores_do_not_hold_setups_commit_back(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    (project / ".gitignore").write_text(".claude/\n__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    git(project, "commit", "-qam", "ignore them")
    own_settings(cli, project)
    assert set_up(cli, project)["files"] == OWN[1:]
    assert begin(cli, project)[0] == 0


def test_begin_refuses_before_it_writes_anything_while_setups_files_are_not_committed(cli, tmp_path: Path):
    """Verify would hold the change for a person: its diff holds .claude/settings.json."""
    project = repository(tmp_path / "p", "main")
    assert cli(project, "setup")[0] == 0
    code, data = begin(cli, project)
    assert (code, data["error"]["code"]) == (1, "setup_uncommitted") and "factory setup --commit" in data["error"]["message"]
    assert not list((project / ".factory" / "tickets").iterdir()) and git(project, "branch", "--show-current") == "main"


def test_ignored_setup_files_do_not_hold_begin_back(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    (project / ".gitignore").write_text(".claude/\n.factory/\n__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    git(project, "commit", "-qam", "ignore them")
    assert cli(project, "setup")[0] == 0
    assert begin(cli, project)[0] == 0


def test_setup_commits_its_own_files_and_nothing_else(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    (project / "staged.txt").write_text("mine\n", encoding="utf-8")
    git(project, "add", "staged.txt")
    set_up(cli, project)
    assert git(project, "show", "--name-only", "--format=", "HEAD").splitlines() == sorted(OWN)
    assert git(project, "diff", "--cached", "--name-only") == "staged.txt"


def test_a_change_of_the_set_up_inside_a_run_is_held_for_a_person(cli, tmp_path: Path):
    """Also when setup's own command commits it on the branch of the run."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["committed"]["files"]) == (0, [])
    assert begin(cli, project)[0] == 0
    assert cli(project, "config", "set-checks", "--test", "true")[0] == 0
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["committed"]["files"]) == (0, [OWN[0], OWN[2], OWN[4]]), data
    (project / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    data = cli(project, "verify", "t1", "--session", "s")[1]
    assert (data["phase"], data["tier"]) == ("parked", "high")


def test_settings_of_the_directors_own_are_left_to_the_director(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    (project / ".claude").mkdir()
    (project / ".claude" / "settings.json").write_text(json.dumps({"env": {"A": "1"}}), encoding="utf-8")
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["error"]["code"]) == (1, "not_setups") and ".claude/settings.json" in data["error"]["message"]
    assert git(project, "log", "--format=%s").splitlines() == ["init"]


def test_settings_the_director_committed_before_setup_are_no_obstacle(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    (project / ".claude").mkdir()
    (project / ".claude" / "settings.json").write_text(json.dumps({"env": {"A": "1"}}), encoding="utf-8")
    git(project, "add", ".claude/settings.json")
    git(project, "commit", "-q", "-m", "my settings")
    assert set_up(cli, project)["files"] == OWN


def test_overrides_of_the_directors_own_are_left_to_the_director(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    assert cli(project, "setup")[0] == 0
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text(encoding="utf-8") + "\n[guard]\nprotect_default_branch = false\n", encoding="utf-8")
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["error"]["code"]) == (1, "not_setups") and ".factory/overrides.toml" in data["error"]["message"]


def test_an_unattended_session_does_not_commit_the_setup(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    code, data, _ = cli(project, "setup", "--commit", env=UNATTENDED)
    assert (code, data["error"]["code"]) == (1, "attended_only")
    assert git(project, "log", "--format=%s").splitlines() == ["init"]


def test_a_commit_hook_that_refuses_leaves_nothing_staged(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    hook = project / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho no thanks\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["error"]["code"]) == (1, "git_failed") and "no thanks" in data["error"]["message"]
    assert git(project, "diff", "--cached", "--name-only") == ""


def test_setup_records_the_branch_the_remote_starts_from(cli, tmp_path: Path):
    origin = repository(tmp_path / "origin", "develop")
    git(tmp_path, "clone", "-q", str(origin), "p")
    project = tmp_path / "p"
    git(project, "switch", "-q", "-c", "feature/x")
    assert cli(project, "setup")[0] == 0
    assert cli(project, "config", "get", "run.default_branch")[1]["value"] == "develop"


def test_a_feature_branch_beside_dev_is_still_worked_on_as_it_is(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "dev")
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "feat/x")
    assert begin(cli, project)[1]["branch"] == "feat/x"


def test_setup_leaves_main_out_of_the_overrides(cli, project: Path):
    assert cli(project, "setup")[0] == 0
    assert "default_branch" not in (project / ".factory" / "overrides.toml").read_text(encoding="utf-8")

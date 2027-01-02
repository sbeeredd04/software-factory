"""The set-up changes after its first commit: the kernel's own lines are committed by its own command, a person's are theirs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git
from test_authority import UNATTENDED
from test_first_run import APP, TEST, begin, change_and_finish, repository, set_up

SETTINGS, IGNORES, OVERRIDES = ".claude/settings.json", ".factory/.gitignore", ".factory/overrides.toml"
SUITE = "python3 -m pytest -q test_app.py"


@pytest.fixture
def project(cli, tmp_path: Path) -> Path:
    made = repository(tmp_path / "p", "main")
    set_up(cli, made)
    return made


def new_command(cli, project: Path) -> None:
    """What factory:setup does for "add my test command"."""
    assert cli(project, "config", "set-checks", "--test", SUITE)[0] == 0
    assert cli(project, "setup")[0] == 0


def test_a_new_test_command_is_committed_like_the_first_one(cli, project: Path):
    """Every run parked on the kernel's own lines, and nothing named the commit that ends it."""
    new_command(cli, project)
    code, data = begin(cli, project)
    assert (code, data["error"]["code"]) == (1, "setup_uncommitted") and "factory setup --commit" in data["error"]["message"]
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["committed"]["files"]) == (0, [SETTINGS, ".factory/installed.json", OVERRIDES]), data
    assert begin(cli, project)[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"


def test_an_unattended_session_is_told_whose_step_it_is(cli, project: Path):
    new_command(cli, project)
    git(project, "commit", "-q", "-m", "mine", "--", SETTINGS)
    env = {**UNATTENDED, "FACTORY_NOW": "2026-01-01T00:00:00Z"}
    (project / ".factory" / "cache" / "preflight.json").write_text(json.dumps(
        {"schema": 1, "at": env["FACTORY_NOW"], "ok": True, "base_sha": git(project, "rev-parse", "HEAD"), "probes": []}), encoding="utf-8")
    code, data = begin(cli, project, env)
    assert (code, data["error"]["code"]) == (1, "setup_uncommitted") and "the director's own session" in data["error"]["message"], data


@pytest.mark.parametrize("name, old, new", [
    (OVERRIDES, "\n[checks]", "\n# ours\n[checks]"),
    (OVERRIDES, "\n[checks]", "\n[checks]\ntimeout_seconds = 5"),
    (OVERRIDES, "\n[checks]", "\n[guard]\nprotect_default_branch = false\n\n[checks]"),
    (IGNORES, "cache/", "cache/\nmine/"),
    (SETTINGS, "{", '{"env": {"A": "1"},'),
], ids=["a comment", "another key", "another table", "the ignore file", "the settings"])
def test_a_line_that_a_person_wrote_there_is_left_to_them(cli, project: Path, name: str, old: str, new: str):
    new_command(cli, project)
    path = project / name
    path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    tip = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(project, "setup", "--commit")
    assert (code, data["error"]["code"]) == (1, "not_setups") and name in data["error"]["message"], data
    assert git(project, "rev-parse", "HEAD") == tip


def test_a_persons_line_holds_the_change_and_the_question_says_who_ends_it(cli, project: Path):
    """begin has no command to name for it, so it does not refuse."""
    with (project / OVERRIDES).open("a", encoding="utf-8") as overrides:
        overrides.write("\n[autopilot]\nmin_free_gb = 0\n")
    assert begin(cli, project)[0] == 0
    (project / "app.py").write_text(APP + "\n", encoding="utf-8")
    data = cli(project, "verify", "t1", "--session", "s")[1]
    assert data["phase"] == "parked" and f"{OVERRIDES} holds more than setup wrote, so the director commits it" in data["brief"], data


@pytest.mark.parametrize("commit", ["before the pass", "after the run"])
def test_a_command_that_changes_inside_a_run_parks_once(cli, project: Path, commit: str):
    """The question names the commit that ends it for good, and the next run starts from that commit."""
    assert begin(cli, project)[0] == 0
    new_command(cli, project)
    (project / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (project / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    data = cli(project, "verify", "t1", "--session", "s")[1]
    assert data["phase"] == "parked" and "once approved, run factory setup --commit" in data["brief"], data
    request = data["plan_request"]
    assert request["plan"] and request["id"]
    assert cli(project, "run", "advance", "t1", "ground", "--session", "s", "--approve-plan", request["id"])[0] == 0
    code, resumed = begin(cli, project)
    assert (code, resumed["lane"], resumed["phase"], resumed["approval_required"]) == (0, "fast", "build", False), resumed
    if commit == "before the pass":
        assert cli(project, "setup", "--commit")[1]["committed"]["sha"]
    else:
        git(project, "add", SETTINGS)
    assert change_and_finish(cli, project)["phase"] == "done"
    code, data = cli(project, "begin", "t2", "--session", "s", "--ask", "fix the farewell")[:2]
    if commit == "after the run":
        assert (code, data["error"]["code"]) == (1, "setup_uncommitted"), data
        assert cli(project, "setup", "--commit")[1]["committed"]["files"] == [".factory/installed.json", OVERRIDES]
        code, data = cli(project, "begin", "t2", "--session", "s", "--ask", "fix the farewell")[:2]
    assert (code, data["branch"], data.get("left_behind")) == (0, "factory/t2", None), data
    assert cli(project, "config", "get", "checks.test")[1]["value"] == [SUITE] and not git(project, "status", "--short", "--", OVERRIDES)


@pytest.mark.parametrize("staged", [False, True])
def test_verify_names_edits_to_an_existing_setup_file(cli, tmp_path: Path, staged: bool):
    project = repository(tmp_path / "p", "main")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert git(project, "ls-tree", "--name-only", "HEAD", OVERRIDES) == OVERRIDES
    assert begin(cli, project)[0] == 0
    assert cli(project, "config", "set-checks", "--test", SUITE)[0] == 0
    if staged:
        git(project, "add", OVERRIDES)
    content = (project / OVERRIDES).read_bytes()
    before = git(project, "diff", "--cached", "--", OVERRIDES)
    assert bool(before) == staged
    data = cli(project, "verify", "t1", "--session", "s")[1]
    assert data["phase"] == "parked" and data["plan_request"]["id"] and not data["evidence"], data
    assert f"changes to {OVERRIDES}" in data["brief"] and "once approved, run factory setup --commit" in data["brief"]
    assert git(project, "diff", "--cached", "--", OVERRIDES) == before
    assert (project / OVERRIDES).read_bytes() == content


def test_setup_advice_distinguishes_new_files_and_discarded_edits(cli, tmp_path: Path):
    from conftest import PLUGIN
    from factory_cli import setup_commit
    from factory_cli.common import Context

    project = repository(tmp_path / "p", "main")
    ctx = Context(project=project, plugin_root=PLUGIN)
    assert cli(project, "setup", "--portable")[0] == 0
    code, data = begin(cli, project)
    assert code == 1 and data["error"]["code"] == "setup_uncommitted"
    assert f"the new {OVERRIDES}" in data["error"]["message"] and "factory setup --commit" in data["error"]["message"]
    assert f"the new {OVERRIDES}" in setup_commit.for_good(ctx)
    assert cli(project, "setup", "--commit")[0] == 0
    assert cli(project, "config", "set-checks", "--test", SUITE)[0] == 0
    code, data = begin(cli, project)
    assert code == 1 and f"changes to {OVERRIDES}" in data["error"]["message"]
    git(project, "restore", "--", OVERRIDES)
    assert setup_commit.for_good(ctx) == ""

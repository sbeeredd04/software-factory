"""A project that is a folder of a bigger repository (docs/ARCHITECTURE.md AD-4, AD-9, AD-10, AD-11).

Git names a file from the top of the repository, the project's patterns and lists name it from the project. Every command and
hook finds the same folder, and each name is compared as the project sees it.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import CLI, PLUGIN, git
from factory_cli import common, facts, land, planted, remote, tier, unmerged
from factory_cli.common import Context, FactoryError
from test_first_run import APP, TEST, begin, change_and_finish, repository, set_up
from test_land import finish, integration, record
from test_principle_checks import principle

A, B = {"CLAUDE_CODE_SESSION_ID": "host-a"}, {"CLAUDE_CODE_SESSION_ID": "host-b"}


@pytest.fixture
def app(cli, project: Path) -> Path:
    """The project "my app", set up in a repository that holds lib/ and a workflow beside it."""
    for name in (".github/workflows/ci.yml", "lib/util.py"):
        (project / name).parent.mkdir(parents=True)
        (project / name).write_text("# one\n", encoding="utf-8")
    folder = repository(project / "my app", "main", commit=False)
    shutil.rmtree(folder / ".git")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "code")
    set_up(cli, folder)
    return folder


def call(where: Path, *args: str, event: dict | None = None, began: Path | None = None) -> dict | None:
    """The CLI as Claude Code starts it in where: a command of the session, or with began a hook of one that started there."""
    env = {key: value for key, value in os.environ.items()
           if key not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "FACTORY_UNATTENDED")}
    env |= {"CLAUDE_PROJECT_DIR": str(began)} if began else {}
    out = subprocess.run([sys.executable, str(CLI), *args], cwd=where, env=env, input=json.dumps(event or {}), capture_output=True,
                         text=True)
    return json.loads(out.stdout) if out.stdout.strip() else None


def denied(where: Path, began: Path, target: Path) -> bool:
    event = {"session_id": "s", "cwd": str(where), "tool_name": "Write", "tool_input": {"file_path": str(target)}}
    return "deny" in json.dumps(call(where, "guard", event=event, began=began))


def test_the_whole_way_in_a_folder_of_the_repository(cli, app: Path, tmp_path: Path):
    """setup, a principle with a scope, begin, change, verify and seal, then a change of a protected path."""
    pid = principle(cli, app, "Product code never prints.")
    (app / "app.py").write_text("print(1)\n" + APP, encoding="utf-8")
    patch = tmp_path / "break.patch"
    patch.write_text(git(app, "diff", "--", "app.py") + "\n", encoding="utf-8")
    git(app, "checkout", "-q", "app.py")
    prove = ("principle", "prove", pid, "--grep", r"\bprint\(", "--scope", "app.py", "--break", str(patch))
    code, data, _ = cli(app, *prove)
    assert (code, data["proven"], data["broken"]["detail"]) == (0, True, "app.py:1"), data
    git(app, "add", "-A")
    git(app, "commit", "-q", "-m", "principle")

    assert begin(cli, app)[0] == 0
    (app / "app.py").write_text("print(1)\n" + APP.replace("hi ", "hello "), encoding="utf-8")
    (app / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    code, data, _ = cli(app, "verify", "t1", "--session", "s")
    found = {entry["check"]: entry["detail"] for entry in data["evidence"] if entry["result"] == "fail"}
    assert (data["verdict"], found) == ("fail", {f"principle {pid}": "violates at app.py:1"}), data
    (app.parent / "beside.txt").write_text("somebody else's\n", encoding="utf-8")
    assert change_and_finish(cli, app)["phase"] == "done"

    assert cli(app, "begin", "t2", "--session", "s", "--ask", "fix the greeting so that it says hey")[0] == 0
    with (app / ".factory" / "overrides.toml").open("a", encoding="utf-8") as settings:
        settings.write("\n[tier]\nhigh_lines = 100000\n")
    (app / "app.py").write_text(APP.replace("hi ", "hey "), encoding="utf-8")
    (app / "test_app.py").write_text(TEST % "hey", encoding="utf-8")
    code, data, _ = cli(app, "verify", "t2", "--session", "s")
    assert (code, data["phase"], data["tier"]) == (0, "parked", "high"), data


@pytest.mark.parametrize("below", ["", "my app", "my app/src/deep", "lib"])
def test_a_hook_and_a_command_find_the_same_project(app: Path, below: str):
    """The hook read CLAUDE_PROJECT_DIR and the command the git top level: one said set up, the other set up a second project."""
    where = app.parent / below
    where.mkdir(parents=True, exist_ok=True)
    line = call(where, "status")["line"]
    hook = call(where, "status", "--hook", event={"session_id": "s", "cwd": str(where)}, began=where)
    assert line in hook["hookSpecificOutput"]["additionalContext"]
    assert (": set up;" in line) == below.startswith("my app")


def test_where_no_project_is_the_line_names_the_one_that_is_set_up(app: Path):
    """An agent that followed "run factory:setup" made a second project at the top."""
    refused = call(app.parent, "begin", "t1", "--session", "s", "--ask", "Fix a")["error"]["message"]
    for text in (call(app.parent, "status")["line"], refused):
        assert "Set up in this repository: my app. To work there, cd to it or pass --project." in text


def test_the_state_of_a_project_is_guarded_wherever_the_session_stands(cli, app: Path, tmp_path: Path):
    other = app.parent / "lib"
    assert begin(cli, app)[0] == 0
    run = app / ".factory" / "runs" / "t1.json"
    assert denied(app, app, run) and denied(app.parent, app.parent, run) and denied(tmp_path, app, run)
    assert cli(other, "setup")[0] == 0
    assert denied(other, other, run) and not denied(other, other, app / "app.py")
    away = repository(tmp_path / "away", "main")
    set_up(cli, away)
    assert denied(away, app, run) and not denied(away, away, run)


@pytest.mark.parametrize("name", [".github/workflows/ci.yml", "lib/.factory/overrides.toml", "my app/.claude/settings.json"])
def test_a_protected_path_counts_beside_the_project_too(app: Path, name: str):
    """The commits of the run carry it, whichever folder it lies in."""
    base, path = git(app, "rev-parse", "HEAD"), app.parent / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# two\n", encoding="utf-8")
    git(app.parent, "add", "-A")
    changed = tier.changed_files(Context(project=app, plugin_root=PLUGIN), base, 1)
    patterns = [*tier.ALWAYS_PROTECTED, ".github/workflows/**", ".claude/settings.json"]
    assert [path for path in changed if tier.protected_match(path, patterns)] == [os.path.relpath(app.parent / name, app)]


def test_a_setting_of_the_users_does_not_change_the_names(app: Path):
    git(app, "config", "diff.relative", "true")
    (app / "app.py").write_text("a = 1\n", encoding="utf-8")
    (app.parent / "lib" / "util.py").write_text("a = 1\n", encoding="utf-8")
    assert common.git_names(app, "diff", "--name-only", "-z") == ["../lib/util.py", "app.py"]


def test_what_is_committed_beside_the_project_after_verify_is_not_verified(cli, app: Path):
    assert begin(cli, app)[0] == 0
    (app / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (app / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    git(app, "commit", "-q", "-am", "fix: say hello")
    assert cli(app, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    (app.parent / ".github" / "workflows" / "ci.yml").write_text("# off\n", encoding="utf-8")
    git(app.parent, "commit", "-q", "-am", "ci: off")
    code, data, _ = cli(app, "seal", "t1", "--session", "s")
    assert (code, data["error"]["code"]) == (1, "patch_changed"), data


def test_a_lane_works_on_the_same_folder_and_lands_it(cli, app: Path):
    """The lane took the top of the main checkout for the place of the state, found none there and kept its own."""
    integration(cli, app)
    lane = app.parent.parent / "lane"
    git(app, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    there = lane / app.name
    assert common.state_home(there) == app.resolve()
    assert cli(there, "begin", "t1", "--session", "t1", "--ask", "fix the greeting so that it says hello")[0] == 0
    assert record(app, "t1")["branch"] == "factory/t1"
    (app.parent / "beside.txt").write_text("somebody else's\n", encoding="utf-8")
    finish(cli, there, "t1", {"app.py": APP.replace("hi ", "hello "), "test_app.py": TEST % "hello"})
    code, data, _ = cli(there, "land", "t1", "--session", "t1")
    assert (code, data.get("phase")) == (0, "done"), data
    assert "hello" in (app / "app.py").read_text(encoding="utf-8")


def test_a_lane_finds_the_project_where_git_ignores_the_state(cli, project: Path):
    app = project / "app"
    app.mkdir()
    (project / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    (app / "a.txt").write_text("1\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "code")
    assert cli(app, "setup")[0] == 0
    git(project, "worktree", "add", "-q", "-b", "x", str(project.parent / "lane"))
    assert ": set up;" in call(project.parent / "lane" / "app", "status")["line"]


def test_the_lane_a_refusal_names_lies_beside_the_repository(cli, app: Path):
    """It was named inside the checkout, and begin at its top found no project."""
    assert begin(cli, app, env=A)[0] == 0
    asked = ("begin", "t2", "--session", "b", "--ask", "fix the other greeting")
    message = cli(app, *asked, env=B)[1]["error"]["message"]
    command, there = re.search(r"`(git -C [^`]+) && cd '([^']+)'`", message).groups()
    subprocess.run(command, shell=True, check=True, capture_output=True)
    assert app.parent.resolve() not in Path(there).parents
    assert cli(Path(there), *asked, env=B)[0] == 0


def test_kernel_state_and_secrets_in_a_lanes_commits_are_named_from_the_project(app: Path):
    base = git(app, "rev-parse", "HEAD")
    (app / ".factory" / "authority.toml").write_text("[authority]\nmerge_integration = true\n", encoding="utf-8")
    (app.parent / "lib" / ".env").write_text("KEY=1\n", encoding="utf-8")
    git(app.parent, "add", "-f", "my app/.factory/authority.toml", "lib/.env")
    git(app, "commit", "-q", "-m", "grants")
    git(app, "branch", "before", base)
    ctx, run = Context(project=app, plugin_root=PLUGIN), {"ticket": "t1", "branch": git(app, "branch", "--show-current"), "base_sha": base}
    with pytest.raises(FactoryError, match=r"kernel's: \.factory/authority\.toml"):
        land._refuse_kernel_state(ctx, run, base, "HEAD")
    with pytest.raises(FactoryError, match=r"\.\./lib/\.env"):
        remote._refuse_secrets(ctx, "before", "HEAD")


def test_work_that_was_squashed_into_the_shared_branch_counts_as_merged(app: Path):
    git(app, "switch", "-q", "-c", "work")
    for text in ("a = 1\n", "a = 2\n"):
        (app / "app.py").write_text(text, encoding="utf-8")
        git(app, "commit", "-q", "-am", text.strip())
    git(app, "switch", "-q", "main")
    git(app, "merge", "-q", "--squash", "work")
    git(app, "commit", "-q", "-m", "squashed")
    assert unmerged.merged(Context(project=app, plugin_root=PLUGIN), "main", "work")


def test_a_committed_file_is_read_from_the_project(app: Path):
    """The recipe is proven again when an input changes at HEAD; none was ever found there."""
    assert facts.committed_sha256(app, "app.py") == facts.sha256(app / "app.py")


def test_a_break_that_names_no_file_of_the_project_is_refused(app: Path):
    """git apply passes over it and says nothing, so the break was never planted."""
    (app / "app.py").write_text("a = 1\n", encoding="utf-8")
    patches = [git(app, "diff", *how) + "\n" for how in ((), ("--relative",))]
    git(app, "checkout", "-q", "app.py")
    assert planted._touched(app, patches[0]) == ["app.py"]
    assert "names no file of the project" in planted._touched(app, patches[1])


@pytest.mark.parametrize("outside", [True, False])
def test_an_imported_batch_in_a_folder_stays_with_its_source(app, cli, outside):
    from test_queue import ticket

    assert begin(cli, app)[0] == 0
    assert change_and_finish(cli, app)["phase"] == "done"
    for name in ("fare", "map"):
        ticket(app, name, name.title(), "Draw the route.")
    git(app, "add", "backlog")
    if outside:
        ticket(app.parent, "fare", "Other fare", "Price a different trip.")
        git(app.parent, "add", "backlog")
    git(app, "commit", "-qm", "Receive assignments")
    head = git(app, "rev-parse", "HEAD")
    assert cli(app, "queue", "sync")[0] == 0
    code, result, _ = cli(app, "begin", "fare", "--session", "later")
    if outside:
        assert code == 1 and result["error"]["code"] == "queue_base"
        assert git(app, "branch", "--show-current") == "factory/t1"
        assert not (app / ".factory/runs/fare.json").exists()
    else:
        assert code == 0 and result["base_sha"] == head
    assert git(app, "rev-parse", "HEAD") == head
    assert (app / "backlog/fare.md").is_file()

"""The director's grants file and the unattended merge guard (AUTOPILOT-DESIGN 4)."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git
from test_authority import UNATTENDED, grant
from test_land import integration

STAY = {"FACTORY_UNATTENDED": "0"}


def merge_allowed(cli, project: Path, env: dict | None = None) -> bool:
    code, data, _ = cli(project, "authority", "check", "merge-integration", env=env)
    assert code == 0, data
    return data["allowed"]


def guard(cli, project: Path, command: str, cwd: Path | None = None, env: dict | None = None, tool: str = "Bash",
          **extra: str):
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd or project),
               "tool_input": {"command": command, **extra} if tool == "Bash" else extra}
    code, data, _ = cli(project, "guard", stdin=json.dumps(payload), env=env)
    assert code == 0
    return data["hookSpecificOutput"]["permissionDecisionReason"] if data else None


def test_an_overrides_grant_is_ignored(cli, project):
    cli(project, "setup")
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + "\n[authority]\nmerge_integration = true\n")
    assert merge_allowed(cli, project, UNATTENDED) is False


def test_the_directors_file_grants_the_merge(cli, project):
    cli(project, "setup")
    grant(project)
    assert merge_allowed(cli, project, UNATTENDED) is True


def test_factory_unattended_0_does_not_clear_a_marked_session(cli, project):
    cli(project, "setup")
    assert cli(project, "autopilot", "mark", env={"CLAUDE_CODE_SESSION_ID": "ap"})[0] == 0
    assert merge_allowed(cli, project, {**STAY, "CLAUDE_CODE_SESSION_ID": "ap"}) is False


def test_a_corrupt_grants_file_grants_nothing(cli, project):
    cli(project, "setup")
    grant(project, "[authority\n")
    code, data, _ = cli(project, "authority", "check", "merge-integration", env=UNATTENDED)
    assert code == 0 and data["allowed"] is False, data


def test_the_agent_cannot_write_the_grants_file(cli, project):
    cli(project, "setup")
    target = str(project / ".factory" / "authority.toml")
    assert "director" in guard(cli, project, "", tool="Write", file_path=target, content="x")
    assert "director" in guard(cli, project, "echo 'unattended = false' > .factory/authority.toml")
    assert "kernel state" in guard(cli, project, "rm .factory/cache/preflight.json")


def test_unattended_only_land_changes_the_integration_branch(cli, project):
    integration(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    assert "only factory land" in guard(cli, project, "git merge factory/t1", env=UNATTENDED)
    assert "only factory land" in guard(cli, project, "git commit -m x", env=UNATTENDED)
    assert "only factory land" in guard(cli, lane, "git push origin dev", cwd=lane, env=UNATTENDED)
    assert "only factory land" in guard(cli, lane, "git push origin factory/t1:dev", cwd=lane, env=UNATTENDED)
    assert guard(cli, lane, "git commit -m wip", cwd=lane, env=UNATTENDED) is None
    assert guard(cli, lane, "git push origin factory/t1", cwd=lane, env=UNATTENDED) is None
    assert guard(cli, project, "git merge factory/t1") is None  # attended: the director's own merge


def test_unattended_a_merge_aimed_at_the_main_checkout_from_a_lane_is_denied(cli, project):
    integration(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    for command in (f"git -C {project} merge factory/t1", f"cd {project} && git merge factory/t1"):
        assert "only factory land" in guard(cli, lane, command, cwd=lane, env=UNATTENDED)


def test_unattended_a_command_may_not_touch_the_switch(cli, project):
    integration(cli, project)
    for command in ("FACTORY_UNATTENDED=0 factory land t1 --session s", "env -u FACTORY_UNATTENDED factory land t1"):
        assert "director's setting" in guard(cli, project, command, env=UNATTENDED)


def test_the_integration_branch_comes_from_the_director_or_the_defaults(cli, project):
    integration(cli, project)
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + '\n[run]\nintegration_branch = "elsewhere"\n')
    assert cli(project, "config", "get", "run.integration_branch")[1]["value"] == "dev"
    assert "only factory land" in guard(cli, project, "git merge factory/t1", env=UNATTENDED)
    grant(project, '[run]\nintegration_branch = "main"\n')
    assert cli(project, "config", "get", "run.integration_branch")[1]["value"] == "main"


def test_unattended_ref_writes_on_the_integration_branch_are_denied(cli, project):
    integration(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    for command in ("git update-ref refs/heads/dev HEAD", "git update-ref dev HEAD", "git branch -f dev factory/t1",
                    "git branch -M factory/t1 dev", "git branch -D dev", "git fetch . factory/t1:dev",
                    "git fetch origin +refs/heads/x:refs/heads/dev", "git checkout -B dev", "git switch -C dev"):
        assert "only factory land" in (guard(cli, lane, command, cwd=lane, env=UNATTENDED) or ""), command
    for command in ("git branch -f factory/t1 HEAD", "git fetch origin", "git fetch origin dev:refs/remotes/origin/dev",
                    "git update-ref refs/heads/factory/t1 HEAD"):
        assert guard(cli, lane, command, cwd=lane, env=UNATTENDED) is None, command


def test_unattended_dropping_variables_for_factory_or_git_is_denied(cli, project):
    integration(cli, project)
    for command in ("env -i factory land t1 --session s", "env - git status", "env -u HOME factory land t1",
                    "env -uHOME git merge factory/t1", "env --unset=PATH factory status",
                    "env --ignore-environment bash -c 'factory land t1'"):
        assert "environment" in (guard(cli, project, command, env=UNATTENDED) or ""), command
    assert guard(cli, project, "env FOO=1 git status", env=UNATTENDED) is None
    assert guard(cli, project, "env -u HOME git merge factory/t1") is None  # attended: not this rule


def test_env_wrapper_options_do_not_hide_the_git_command(cli, project):
    integration(cli, project)
    assert "only factory land" in (guard(cli, project, "env -C . git merge factory/t1", env=UNATTENDED) or "")
    assert guard(cli, project, "sudo -u root git merge factory/t1", env=UNATTENDED) is not None  # sudo resets the env

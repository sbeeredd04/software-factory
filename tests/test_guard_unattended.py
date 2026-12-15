"""Unattended guard rules beyond the merge itself: environment resets and nested agents (round 3).

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

from test_authority import UNATTENDED
from test_authority_grants import guard
from test_land import integration


def test_every_environment_clearing_wrapper_is_denied(cli, project):
    integration(cli, project)
    for command in ("env -i ls", "env - make test", "env -u HOME npm test", "env -iv true", "env --unset=PATH ls",
                    "exec -c ls", "sudo ls", "su -c 'make test' someone", "doas ls", "nohup env -i ls",
                    "env -S '-i ls'", "FOO=1 env -i ls"):
        assert "environment" in (guard(cli, project, command, env=UNATTENDED) or ""), command


def test_env_options_are_read_only_in_front_of_the_command(cli, project):
    integration(cli, project)
    for command in ("env A=1 grep -i x README.md", "env FOO=1 ls -u", "env X=1 git push -u origin feat", "ls -i",
                    "env A=1 git status"):
        assert guard(cli, project, command, env=UNATTENDED) is None, command
    assert guard(cli, project, "env -i ls") is None  # attended: not this rule


def test_a_nested_agent_cli_is_denied(cli, project):
    integration(cli, project)
    for command in ("claude -p hi", "/usr/local/bin/claude --resume", "codex exec x", "cursor-agent -p x",
                    "npx @anthropic-ai/claude-code -p x", "FOO=1 claude", "cd sub && claude", "nohup codex x"):
        assert "agent" in (guard(cli, project, command, env=UNATTENDED) or ""), command
    for command in ("cat .claude/settings.json", "ls .claude", "grep claude README.md", "git log --grep codex"):
        assert guard(cli, project, command, env=UNATTENDED) is None, command
    assert guard(cli, project, "claude -p hi") is None  # attended: not this rule


def test_a_worktree_add_that_resets_the_integration_branch_is_denied(cli, project):
    integration(cli, project)
    for command in ("git worktree add -B dev ../x factory/t1", "git worktree add -f -b dev ../x HEAD",
                    "git worktree add ../x -B dev"):
        assert "only factory land" in (guard(cli, project, command, env=UNATTENDED) or ""), command
    assert guard(cli, project, "git worktree add -b factory/t2 ../x dev", env=UNATTENDED) is None


def test_a_shell_c_body_and_an_xargs_command_get_the_same_rules(cli, project):
    integration(cli, project)
    merge = "only factory land"
    for command, words in (("bash -c 'git merge factory/t1'", merge), ("sh -lc \"cd . && git merge factory/t1\"", merge),
                           ("zsh -c 'bash -c \"git merge factory/t1\"'", merge), ("bash -c 'env -i ls'", "environment"),
                           ("bash -c 'claude -p x'", "agent"), ("xargs claude", "agent"),
                           ("echo t1 | xargs -I{} git merge factory/{}", merge), ("xargs -n1 bash -c 'codex exec x'", "agent")):
        assert words in (guard(cli, project, command, env=UNATTENDED) or ""), command
    for command in ("bash -c 'ls -la'", "sh -c 'git status'", "xargs grep -l claude", "bash script.sh"):
        assert guard(cli, project, command, env=UNATTENDED) is None, command


def test_a_shell_c_body_gets_the_attended_rules_too(cli, project):
    integration(cli, project)
    assert "kernel" in (guard(cli, project, "bash -c 'echo {} > .factory/authority.toml'") or "")
    assert guard(cli, project, "sh -c 'git push --force origin feat'") is not None


def test_a_pty_wrapper_in_command_position_is_denied(cli, project):
    integration(cli, project)
    for command in ("script -q /dev/null factory autopilot unmark ap-1", "/usr/bin/script -q /dev/null ls",
                    "unbuffer make test", "expect run.exp", "socat - EXEC:ls,pty", "nohup script -q /dev/null x",
                    "cd sub && script -q log ls"):
        assert "terminal" in (guard(cli, project, command, env=UNATTENDED) or ""), command
    for command in ("ls script", "cat scripts/check.sh", "bash scripts/check.sh", "grep expect README.md"):
        assert guard(cli, project, command, env=UNATTENDED) is None, command
    assert guard(cli, project, "script -q /dev/null ls") is None  # attended: not this rule


def test_an_unset_or_export_of_a_computed_name_is_denied(cli, project):
    integration(cli, project)
    for command in ("V=CLAUDE_CODE_SESSION; unset ${V}_ID", "unset $(echo FACTORY_UNATTENDE)D", "unset $N",
                    "export ${X}ED=0", "export -n $NAME", "env -u $V ls"):
        assert guard(cli, project, command, env=UNATTENDED), command
    for command in ("unset FOO", "export PATH=$PATH:/opt/bin", "export A=$B", "echo $HOME"):
        assert guard(cli, project, command, env=UNATTENDED) is None, command

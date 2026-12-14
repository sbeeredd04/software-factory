"""Guard rules that hold only while unattended (AUTOPILOT-DESIGN 4): land is the only merge.

Unattended, the agent may not change the integration branch itself: git merge, pull, commit,
cherry-pick, rebase, reset, revert or am in a checkout on that branch is denied, and so is a
push that names it (or pushes the current branch while on it). `factory land` merges from
the kernel, outside the guard, and only on a bound pass with the director's grant. A command
that sets or unsets FACTORY_UNATTENDED is denied too: the guard runs in the session's
environment, so it sees the switch the command tries to drop.

Known gaps, not chased: `git fetch . x:dev`, `git update-ref`, `git branch -f`, and git run
through another interpreter. When the integration branch cannot be read, every rule here
applies as if the checkout were on it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from factory_cli import config, project
from factory_cli.common import Context, FactoryError
from factory_cli.shell import Step, git_args

CHANGES_BRANCH = {"merge", "pull", "commit", "cherry-pick", "rebase", "reset", "revert", "am"}
MERGE_REASON = (
    "Unattended, only factory land changes the integration branch '{branch}': it merges a bound pass "
    "when the director granted merge_integration, and otherwise records merge-ready. Work on the "
    "run's own branch in its lane, then run factory land."
)
SWITCH_REASON = ("Unattended mode is the director's setting: do not set or unset FACTORY_UNATTENDED or "
                 "CLAUDE_CODE_SESSION_ID in a command.")
SWITCHES = ("FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID")
_UNKNOWN = "\0unknown"


def _branch(workdir: Path | None) -> str | None:
    if workdir is None:
        return None
    try:
        out = subprocess.run(["git", "-C", str(workdir), "symbolic-ref", "--short", "-q", "HEAD"],
                             capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def _integration(ctx: Context) -> str:
    try:
        return str(config.load(ctx)["run"]["integration_branch"])
    except (FactoryError, OSError, KeyError, TypeError):
        return _UNKNOWN


def _push_names(args: list[str]) -> list[str] | None:
    from factory_cli.guard import push_targets  # guard imports this module
    return push_targets(args, None)


def block(ctx: Context, steps: list[Step], host: str | None = None) -> str | None:
    """The deny reason for an unattended session's command that bypasses land, or None."""
    if not project.unattended(ctx, host):
        return None
    into: str | None = None
    for tokens, cwd in steps:
        if any(switch in token for token in tokens for switch in SWITCHES):
            return SWITCH_REASON
        parsed = git_args(tokens, cwd)
        if parsed is None or (parsed[0] not in CHANGES_BRANCH and parsed[0] != "push"):
            continue
        into = into or _integration(ctx)
        shown = "unknown" if into == _UNKNOWN else into
        sub, args, workdir = parsed
        on_it = into == _UNKNOWN or _branch(workdir or cwd) in (into, None)
        if sub == "push":
            targets = _push_names(args)
            hit = on_it if targets is None else (into == _UNKNOWN or "*" in targets or into in targets)
        else:
            hit = on_it
        if hit:
            return MERGE_REASON.format(branch=shown)
    return None

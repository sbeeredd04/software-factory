"""Guard rules that hold only while unattended (AUTOPILOT-DESIGN 4): land is the only merge.

Unattended, the agent may not change the integration branch itself: git merge, pull, commit,
cherry-pick, rebase, reset, revert or am in a checkout on that branch is denied, and so is a
push that names it (or pushes the current branch while on it). `factory land` merges from
the kernel, outside the guard, and only on a bound pass with the director's grant. A command
that sets or unsets FACTORY_UNATTENDED or CLAUDE_CODE_SESSION_ID is denied too: the guard runs in the session's
environment, so it sees the switch the command tries to drop.

Ref writes that move the integration branch from anywhere are denied too: update-ref on it,
branch -f/-M/-C/-D naming it, checkout -B and switch -C to it, and a fetch refspec whose
destination is it. So is an `env` that drops variables (-i, -, -u, --unset) in front of factory,
git, a shell or python, since that would strip FACTORY_UNATTENDED or CLAUDE_CODE_SESSION_ID. When
the integration branch cannot be read, every rule here applies as if the checkout were on it.

Threat model. These rules read the Bash command string, so they are defence in depth, not a
boundary: an agent that wants to can bypass them (a script file, another interpreter, an alias,
git plumbing not listed here, a path the parser cannot resolve). They stop the honest mistake and
the obvious shortcut. The hard merge gate is server-side branch protection on the integration
branch that requires the verifier's status check, so that nothing but a verified merge can land
there whatever runs on the machine; it belongs to stage 2 (AUTOPILOT-DESIGN).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from factory_cli import config, project
from factory_cli.common import Context, FactoryError
from factory_cli.shell import Step, git_args, is_operator, strip_prefix

CHANGES_BRANCH = {"merge", "pull", "commit", "cherry-pick", "rebase", "reset", "revert", "am"}
MERGE_REASON = (
    "Unattended, only factory land changes the integration branch '{branch}': it merges a bound pass "
    "when the director granted merge_integration, and otherwise records merge-ready. Work on the "
    "run's own branch in its lane, then run factory land."
)
SWITCH_REASON = ("Unattended mode is the director's setting: do not set or unset FACTORY_UNATTENDED or "
                 "CLAUDE_CODE_SESSION_ID in a command.")
SWITCHES = ("FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID")
ENV_REASON = ("Unattended, a command may not run factory, git, a shell or python under an env that drops variables "
              "(env -i, env -, env -u, --unset): it would strip the unattended switch.")
_DROPS = ("-i", "-", "--ignore-environment", "-u", "--unset")
_RUNNERS = {"factory", "git", "sh", "bash", "zsh", "dash", "ksh"}
_BRANCH_FORCE = {"-f", "--force", "-M", "-C", "-D", "-d", "--delete", "-m", "--move", "-c", "--copy"}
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


def _drops_env(tokens: list[str]) -> bool:
    """An env wrapper that drops variables in front of factory, git, a shell or python."""
    words = [t for t in tokens if not is_operator(t)]
    starts = [i for i, w in enumerate(words) if Path(w).name == "env"]
    for start in starts:
        rest = words[start + 1:]
        drops = any(w in _DROPS or w.startswith(("-u", "--unset=")) for w in rest if w.startswith("-") or w == "-")
        target = strip_prefix(words[start:])
        name = Path(target[0]).name if target else ""
        if drops and (name in _RUNNERS or name.startswith("python")):
            return True
    return False


def _names(ref: str) -> str:
    ref = ref.lstrip("+")
    return ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref


def _moves_ref(sub: str, args: list[str], into: str) -> bool:
    """A git ref write that changes the integration branch wherever the checkout is."""
    plain = [a for a in args if not a.startswith("-")]
    hits = into == _UNKNOWN
    if sub == "update-ref":
        return "--stdin" in args or bool(plain) and (hits or _names(plain[0]) == into)
    if sub == "branch" and any(a in _BRANCH_FORCE or (a[:1] == "-" and a[1:2] != "-" and set(a[1:]) & set("fMCDdmc"))
                               for a in args):
        return hits or into in plain
    if sub in ("checkout", "switch"):
        for i, arg in enumerate(args[:-1]):
            if arg in ("-B", "-C", "--force-create"):
                return hits or args[i + 1] == into
        return False
    if sub == "fetch":
        return any(":" in a and (hits or _names(a.split(":", 1)[1]) == into) for a in plain[1:])
    return False


def block(ctx: Context, steps: list[Step], host: str | None = None) -> str | None:
    """The deny reason for an unattended session's command that bypasses land, or None."""
    if not project.unattended(ctx, host):
        return None
    into: str | None = None
    for tokens, cwd in steps:
        if any(switch in token for token in tokens for switch in SWITCHES):
            return SWITCH_REASON
        if _drops_env(tokens):
            return ENV_REASON
        parsed = git_args(tokens, cwd)
        if parsed is None:
            continue
        into = into or _integration(ctx)
        if _moves_ref(parsed[0], parsed[1], into):
            return MERGE_REASON.format(branch="unknown" if into == _UNKNOWN else into)
        if parsed[0] not in CHANGES_BRANCH and parsed[0] != "push":
            continue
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

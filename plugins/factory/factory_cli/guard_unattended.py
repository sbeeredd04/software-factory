"""Guard rules that hold only while unattended (AUTOPILOT-DESIGN 4): land is the only merge.

Unattended, the agent may not change the integration branch itself: git merge, pull, commit,
cherry-pick, rebase, reset, revert or am in a checkout on that branch is denied, and so is a
push that names it (or pushes the current branch while on it). `factory land` merges from
the kernel, outside the guard, and only on a bound pass with the director's grant. A command
that sets or unsets FACTORY_UNATTENDED or CLAUDE_CODE_SESSION_ID is denied too: the guard runs in the session's
environment, so it sees the switch the command tries to drop. So is an unset or export of a computed name
($ in the name), and a terminal wrapper (script, unbuffer, expect, socat) in command position, which
would hand a command the terminal the director's steps ask for.

Ref writes that move the integration branch from anywhere are denied too: update-ref on it,
branch -f/-M/-C/-D naming it, checkout -B and switch -C to it, and a fetch refspec whose
destination is it. So is any command under a wrapper that clears or resets the environment (env -i,
env -, env -u, env -S, exec -c, setpriv --reset-env, sudo, su, doas, runuser), whatever follows, since
that would strip FACTORY_UNATTENDED or CLAUDE_CODE_SESSION_ID; only the wrapper chain in command
position is read. So is starting another agent CLI (claude, codex, cursor-agent, directly or through
npx and the like), which would run outside the session's mark. So is `factory land --approve`
(any abbreviation; land's parser also accepts none), the director's approval of a merge, and so
is `factory remote protect`, and so are the re-waker's tick (`factory autopilot wake`) and scheduling a job (launchctl, crontab), since the re-waker is
the director's. So is `gh pr merge` and a `gh api` write to a merge, protection,
ruleset, status or check-run path: unattended, a pull request merges only through factory land
--remote, on a green factory/verify. When
the integration branch cannot be read, every rule here applies as if the checkout were on it.

Threat model. These rules read the Bash command string. They catch mistakes and the obvious
shortcut; they are not a security boundary, and neither are the kernel's own refusals
(land_approve.py, autopilot.require_terminal). No local check stops a determined agent running as
the same user on the same host: it can use a script file, another interpreter, an alias, git
plumbing not listed here or a path the parser cannot resolve, detach a child reparented to init,
or write kernel files directly. So unattended landing is remote-only (land_approve.remote_only),
and the hard merge gate is server-side branch protection on the integration branch requiring the
verifier's status check, with an agent token that has no admin and no workflow permission
(remote.py, factory remote protect; who can still bypass it is in ARCHITECTURE.md).
"""

from __future__ import annotations

import contextlib
import re
import subprocess
from pathlib import Path

from factory_cli import config, project, waker
from factory_cli.common import Context, FactoryError
from factory_cli.shell import _ASSIGN_RE, Step, git_args, is_operator, strip_prefix

CHANGES_BRANCH = {"merge", "pull", "commit", "cherry-pick", "rebase", "reset", "revert", "am"}
MERGE_REASON = (
    "Unattended, only factory land changes the integration branch '{branch}': it merges a bound pass "
    "when the director granted merge_integration, and otherwise records merge-ready. Work on the "
    "run's own branch in its lane, then run factory land."
)
STAND_IN_REASON = (
    "Unattended, no session changes '{branch}': finished work goes into it, and only a person merges into the branch a "
    "repository starts from. Work on the run's own branch, then run factory seal; with a remote, factory land --remote "
    "opens the pull request and leaves it ready to merge."
)
SWITCH_REASON = ("Unattended mode is the director's setting: do not set or unset FACTORY_UNATTENDED or "
                 "CLAUDE_CODE_SESSION_ID in a command.")
SWITCHES = ("FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID")
# Reading the session id is how a command names its own session (--session "$CLAUDE_CODE_SESSION_ID"); only the
# plain expansions count as reads: ${NAME:=x}, ${!NAME}, NAME=, export, unset, read and env NAME= stay denied.
_SESSION_READ = re.compile(r"\$\{CLAUDE_CODE_SESSION_ID\}|\$CLAUDE_CODE_SESSION_ID(?![A-Za-z0-9_])")
ENV_REASON = ("Unattended, no command may run under a wrapper that clears or resets the environment (env -i, env -, "
              "env -u, env -S, exec -c, sudo, su, doas, runuser): it would strip the unattended switch. Run the "
              "command directly.")
AGENT_REASON = ("Unattended, do not start another agent CLI (claude, codex, cursor-agent): a nested agent runs "
                "outside this session's mark and guard. Do the work in this session, or use a subagent.")
UNMARK_REASON = ("Unattended, no session may clear a session's unattended mark: the marks are the director's. "
                 "Carry on unattended.")
WAKE_REASON = ("Unattended, no session may run the re-waker's tick (factory autopilot wake): it launches a command "
               "outside this guard, and the schedule is the director's. Carry on unattended.")
GH_REASON = ("Unattended, only factory land merges, and only through it: do not merge a pull request with gh, "
             "and do not change branch protection, rulesets, statuses or check runs. Run factory land ID --session S "
             "--remote, which merges when factory/verify is green.")
PROTECT_REASON = ("Unattended, no session may change the merge gate: branch protection is the director's. Carry on "
                  "with factory next.")
SCHEDULE_REASON = ("Unattended, no session may schedule itself (launchctl, crontab): the re-waker is the "
                   "director's, installed from factory autopilot waker --print. Carry on with factory next.")
_SCHEDULERS = {"launchctl", "crontab"}
PTY_REASON = ("Unattended, no command may run under a terminal wrapper (script, unbuffer, expect, socat): it hands "
              "the command the terminal the director's steps ask for. Run the command directly.")
_PTY = {"script", "unbuffer", "expect", "socat"}
COMPUTED_REASON = ("Unattended, do not unset or export a variable whose name is computed ($ in the name): it can "
                   "drop the unattended switch past this guard. Name the variable literally.")
APPROVE_REASON = ("Unattended, no session may approve a merge: approvals are the director's. Leave the run at "
                  "merge-ready and carry on with factory next.")
_RESETTERS = {"sudo", "su", "doas", "runuser"}  # each starts from a fresh environment by default
_PASS = {"command", "nohup", "time", "builtin", "nice", "timeout", "stdbuf"}
_VALUED = {"-C", "--chdir", "-a", "-n", "--adjustment", "-s", "--signal", "-k", "--kill-after"}
_AGENTS = {"claude", "codex", "cursor-agent"}
_AGENT_PACKAGES = ("claude-code", "@openai/codex", "cursor-agent")
_PACKAGE_RUNNERS = {"npx", "bunx", "pnpx", "pnpm", "yarn", "npm", "bun"}
_BRANCH_FORCE = {"-f", "--force", "-M", "-C", "-D", "-d", "--delete", "-m", "--move", "-c", "--copy"}
_UNKNOWN = "\0unknown"
_GATE_PATH = re.compile(r"/(protection|rulesets|statuses|check-runs|merges?)(/|$|\b)")
_GH_WRITES = ("-f", "-F", "--field", "--raw-field", "--input")


def _branch(workdir: Path | None) -> str | None:
    if workdir is None:
        return None
    try:
        out = subprocess.run(["git", "-C", str(workdir), "symbolic-ref", "--short", "-q", "HEAD"],
                             capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def _integration(ctx: Context) -> list[str]:
    """The branches only land changes: the integration branch, and the one finished work goes into where it has to stand
    in for it."""
    from factory_cli import unmerged  # it imports runs, which the guard's other callers load later

    try:
        return list(dict.fromkeys((config.integration_branch(ctx), unmerged.into(ctx)[0])))
    except (FactoryError, OSError, KeyError, TypeError):
        return [_UNKNOWN]


def _push_names(args: list[str]) -> list[str] | None:
    from factory_cli.guard import push_targets  # guard imports this module
    return push_targets(args, None)


def _clearing_option(wrapper: str, option: str) -> bool:
    if wrapper == "env":
        return option in ("-", "--ignore-environment") or option.startswith(("--unset", "--split-string")) or (
            not option.startswith("--") and bool(set(option[1:]) & set("iuS")))
    if wrapper == "exec":
        return not option.startswith("--") and "c" in option[1:]
    return option == "--reset-env"  # setpriv


def _clears_env(tokens: list[str]) -> bool:
    """The command runs under a wrapper that clears or resets the environment. Only the wrapper
    chain in command position is read, so options of the command itself never count."""
    words, index = [t for t in tokens if not is_operator(t)], 0
    while index < len(words):
        word, name = words[index], Path(words[index]).name
        if _ASSIGN_RE.match(word):
            index += 1
            continue
        if name in _RESETTERS:
            return True
        if name not in ("env", "exec", "setpriv") and name not in _PASS:
            return False
        index += 1
        while index < len(words) and words[index].startswith("-"):
            if _clearing_option(name, words[index]):
                return True
            index += 2 if words[index] in _VALUED else 1
        if name == "timeout" and index < len(words):
            index += 1  # the duration
    return False


def _starts_agent(tokens: list[str]) -> bool:
    """The command in command position is an agent CLI, directly or through a package runner."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    while words and Path(words[0]).name in _PASS:
        words = strip_prefix(words[1:])
    name = Path(words[0]).name if words else ""
    if name in _AGENTS:
        return True
    return name in _PACKAGE_RUNNERS and any(
        any(package in word for package in _AGENT_PACKAGES) or word in _AGENTS for word in words[1:])


def _command_word(tokens: list[str]) -> tuple[str, list[str]]:
    """The command in command position past assignments and pass-through wrappers, and its arguments."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    while words and Path(words[0]).name in _PASS:
        words = strip_prefix(words[1:])
    return (Path(words[0]).name, words[1:]) if words else ("", [])


def _computed_name(tokens: list[str]) -> bool:
    """unset NAME or export NAME[=value] where NAME holds a $ (the value may)."""
    name, args = _command_word(tokens)
    if name == "unset":
        return any("$" in arg for arg in args)
    return name == "export" and any("$" in arg.split("=", 1)[0] for arg in args)


def _gh_gate(tokens: list[str]) -> bool:
    """gh pr merge, or a gh api write to a merge, protection, ruleset, status or check-run path."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    if not words or Path(words[0]).name != "gh":
        return False
    if words[1:3] == ["pr", "merge"]:
        return True
    if words[1:2] != ["api"] or not any(_GATE_PATH.search(word) for word in words[2:]):
        return False
    for i, word in enumerate(words[2:], start=2):
        method = word.split("=", 1)[1] if word.startswith("--method=") else (
            word[2:] if word.startswith("-X") and len(word) > 2 else
            (words[i + 1] if word in ("-X", "--method") and i + 1 < len(words) else None))
        if (method and method.upper() != "GET") or word in _GH_WRITES or word.startswith(("-f", "-F", "--field=", "--raw-field=", "--input=")):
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
    if sub == "worktree" and args[:1] == ["add"]:
        return any(arg in ("-B", "-b") and (hits or args[i + 1] == into) for i, arg in enumerate(args[:-1]))
    if sub == "fetch":
        return any(":" in a and (hits or _names(a.split(":", 1)[1]) == into) for a in plain[1:])
    return False


def block(ctx: Context, steps: list[Step], host: str | None = None) -> str | None:
    """The deny reason for an unattended session's command that bypasses land, or None."""
    if not project.unattended(ctx, host):
        return None
    with contextlib.suppress(FactoryError, OSError):
        waker.beat(ctx, host, "guard")
    kept: list[str] = []
    for tokens, cwd in steps:
        if any(switch in _SESSION_READ.sub("", token) for token in tokens for switch in SWITCHES):
            return SWITCH_REASON
        if _computed_name(tokens):
            return COMPUTED_REASON
        if _command_word(tokens)[0] in _PTY:
            return PTY_REASON
        if _starts_agent(tokens):
            return AGENT_REASON
        if any(tokens[i:i + 2] == ["autopilot", "unmark"] for i in range(len(tokens) - 1)):
            return UNMARK_REASON
        if any(tokens[i:i + 2] == ["autopilot", "wake"] for i in range(len(tokens) - 1)):
            return WAKE_REASON
        if "land" in tokens and any(t.startswith("--approve") for t in tokens):
            return APPROVE_REASON
        if any(tokens[i:i + 2] == ["remote", "protect"] for i in range(len(tokens) - 1)):
            return PROTECT_REASON
        if _gh_gate(tokens):
            return GH_REASON
        words = strip_prefix([t for t in tokens if not is_operator(t)])
        if words and Path(words[0]).name in _SCHEDULERS:
            return SCHEDULE_REASON
        if _clears_env(tokens):
            return ENV_REASON
        parsed = git_args(tokens, cwd)
        if parsed is None:
            continue
        kept = kept or _integration(ctx)
        hit = next((into for into in kept if _changes(parsed, cwd, into)), None)
        if hit:
            reason = MERGE_REASON if hit == kept[0] else STAND_IN_REASON  # the integration branch comes first
            return reason.format(branch="unknown" if hit == _UNKNOWN else hit)
    return None


def _changes(parsed: tuple, cwd: Path | None, into: str) -> bool:
    """The git command moves branch into: a ref write from anywhere, or a commit, merge or push in a checkout on it."""
    sub, args, workdir = parsed
    if _moves_ref(sub, args, into):
        return True
    if sub not in CHANGES_BRANCH and sub != "push":
        return False
    on_it = into == _UNKNOWN or _branch(workdir or cwd) in (into, None)
    targets = _push_names(args) if sub == "push" else None
    return on_it if targets is None else (into == _UNKNOWN or "*" in targets or into in targets)

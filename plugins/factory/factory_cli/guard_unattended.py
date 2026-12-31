"""Guard rules that hold only while unattended (AUTOPILOT-DESIGN 4): land is the only merge.

Unattended, the agent may not change the integration branch itself: any git command that moves it is
denied (follow.moved says which branches one moves). `factory land` merges from
the kernel, outside the guard, and only on a bound pass with the director's grant. A command
that sets or unsets FACTORY_UNATTENDED or CLAUDE_CODE_SESSION_ID is denied too: the guard runs in the session's
environment, so it sees the switch the command tries to drop. So is an unset or export of a computed name
($ in the name), and a terminal wrapper (script, unbuffer, expect, socat) in command position, which
would hand a command the terminal the director's steps ask for.

So is any command under a wrapper that clears or resets the environment (env -i,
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

from factory_cli import config, project, waker
from factory_cli.common import Context, FactoryError
from factory_cli.follow import Step, moved
from factory_cli.shell import command_name, command_words, git_args, unredirected, unwrap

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
IMPROVE_REASON = "Only an attended session can approve or revoke project lessons. Leave the proposal for review."
_RESETTERS = {"sudo", "su", "doas", "runuser"}  # each starts from a fresh environment by default
_AGENTS = {"claude", "codex", "cursor-agent"}
_AGENT_PACKAGES = ("claude-code", "@openai/codex", "cursor-agent")
_PACKAGE_RUNNERS = {"npx", "bunx", "pnpx", "pnpm", "yarn", "npm", "bun"}
_UNKNOWN = "\0unknown"
_GATE_PATH = re.compile(r"/(protection|rulesets|statuses|check-runs|merges?)(/|$|\b)")
_GH_WRITES = ("-f", "-F", "--field", "--raw-field", "--input")


def _integration(ctx: Context) -> list[str]:
    """The branches only land changes: the integration branch, and the one finished work goes into where it has to stand
    in for it."""
    from factory_cli import unmerged  # it imports runs, which the guard's other callers load later

    try:
        return list(dict.fromkeys((config.integration_branch(ctx), unmerged.into(ctx)[0])))
    except (FactoryError, OSError, KeyError, TypeError):
        return [_UNKNOWN]


def _clearing_option(wrapper: str, option: str) -> bool:
    if not option.startswith("-"):
        return False  # the value of the option before
    if wrapper == "env":
        return option in ("-", "--ignore-environment") or option.startswith(("--unset", "--split-string")) or (
            not option.startswith("--") and bool(set(option[1:]) & set("iuS")))
    if wrapper == "exec":
        return not option.startswith("--") and "c" in option[1:]
    return option == "--reset-env"  # setpriv


def _clears_env(tokens: list[str]) -> bool:
    """The command runs under a wrapper that clears or resets the environment. Only what stands before the program is
    read, so options of the command itself never count."""
    before, words = unwrap(unredirected(tokens))
    return any(name in _RESETTERS or any(_clearing_option(name, option) for option in options)
               for name, options in [*before, (command_name(words), [])])


def _starts_agent(words: list[str]) -> bool:
    """The program is an agent CLI, directly or through a package runner."""
    name = command_name(words)
    if name in _AGENTS:
        return True
    return name in _PACKAGE_RUNNERS and any(
        any(package in word for package in _AGENT_PACKAGES) or word in _AGENTS for word in words[1:])


def _computed_name(words: list[str]) -> bool:
    """unset NAME or export NAME[=value] where NAME holds a $ (the value may)."""
    name, args = command_name(words), words[1:]
    if name == "unset":
        return any("$" in arg for arg in args)
    return name == "export" and any("$" in arg.split("=", 1)[0] for arg in args)


def _gh_gate(words: list[str]) -> bool:
    """gh pr merge, or a gh api write to a merge, protection, ruleset, status or check-run path."""
    if command_name(words) != "gh":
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


def block(ctx: Context, steps: list[Step], host: str | None = None) -> str | None:
    """The deny reason for an unattended session's command that bypasses land, or None."""
    if not project.unattended(ctx, host):
        return None
    with contextlib.suppress(FactoryError, OSError):
        waker.beat(ctx, host, "guard")
    kept: list[str] = []
    for tokens, cwd, worlds in steps:
        if any(switch in _SESSION_READ.sub("", token) for token in tokens for switch in SWITCHES):
            return SWITCH_REASON
        words = command_words(tokens)
        if _computed_name(words):
            return COMPUTED_REASON
        if command_name(words) in _PTY:
            return PTY_REASON
        if _starts_agent(words):
            return AGENT_REASON
        if any(tokens[i:i + 2] == ["autopilot", "unmark"] for i in range(len(tokens) - 1)):
            return UNMARK_REASON
        if any(tokens[i:i + 2] == ["autopilot", "wake"] for i in range(len(tokens) - 1)):
            return WAKE_REASON
        if "land" in tokens and any(t.startswith("--approve") for t in tokens):
            return APPROVE_REASON
        if ("improve" in words and any(t.partition("=")[0] in ("--approve", "--revoke") for t in words)
                and any(t.rsplit("/", 1)[-1] in ("factory", "sstack") for t in words[:words.index("improve")])):
            return IMPROVE_REASON
        if any(tokens[i:i + 2] == ["remote", "protect"] for i in range(len(tokens) - 1)):
            return PROTECT_REASON
        if _gh_gate(words):
            return GH_REASON
        if command_name(words) in _SCHEDULERS:
            return SCHEDULE_REASON
        if _clears_env(tokens):
            return ENV_REASON
        parsed = git_args(tokens, cwd)
        if parsed is None:
            continue
        kept = kept or _integration(ctx)
        names = moved(parsed, worlds)
        hit = next((into for into in kept if {into, "*", None} & names or into == _UNKNOWN and names), None)
        if hit:
            reason = MERGE_REASON if hit == kept[0] else STAND_IN_REASON  # the integration branch comes first
            return reason.format(branch="unknown" if hit == _UNKNOWN else hit)
    return None

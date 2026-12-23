"""PreToolUse guard (ARCHITECTURE.md AD-7, AD-11): deny or stay silent, never allow or ask.

Reads one hook event from stdin. Prints a deny decision, or nothing. Any internal
error stays silent and writes one line to stderr, so a guard fault never blocks work.
Shell parsing lives in shell.py and the protected paths in protect.py.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from factory_cli import config, guard_unattended, protect, setup_commit
from factory_cli.common import Context, FactoryError
from factory_cli.shell import (  # noqa: F401  re-exported for callers and tests
    Step, absolute, command_name, expand, git_args, glob_child, is_operator, nested, resolvable, segments,
    strip_prefix, tokenize, with_cwd,
)

FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
TEMP_ROOTS = ("/tmp", "/private/tmp", "/var/folders")
_PUSH_VALUE_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}

FROZEN_REASON = protect.FROZEN_REASON
FORCE_REASON = "Push without force; rebase onto the remote branch or open a new branch instead."
BRANCH_REASON = (
    "Do not commit or push to the default branch '{branch}'. Create a branch "
    "(git switch -c <name>) and commit there, then push that branch and open a pull request."
)
RM_REASON = (
    "rm with -r or -f on {path} reaches outside the project and the temp directory. "
    "Remove only paths inside the repo or the temp directory, by their exact path."
)
# One call that only reads its standard input, fed by a quoted heredoc and alone on its line: the shell hands the body over
# unread. Its arguments are plain words, quoted words the shell expands nothing in, or the session id, so the shell runs
# nothing inside the call.
_PLAIN = r"(?:[\w.:,@%+=/-]+|'[^'\n]*'|\"[^\"$`\\\n]*\")"
_SESSION = r"\$CLAUDE_CODE_SESSION_ID|\$\{CLAUDE_CODE_SESSION_ID\}"
_READER = re.compile(
    rf"((?:cd {_PLAIN} && )?(?:factory (?:assume|strike|intent append)|gh (?:pr|issue) (?:create|edit|comment))"
    rf"(?: (?:{_PLAIN}|{_SESSION}|\"(?:{_SESSION})\"))+) ?<< ?(['\"])(\w+)\2 *")
_FAULTS = (
    FactoryError, OSError, ValueError, TypeError, KeyError, AttributeError,
    IndexError, re.error, subprocess.SubprocessError, RuntimeError,
)


def deny(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


# ---------- force push (AD-11) ----------

def _push_parts(args: list[str]) -> tuple[bool, list[str]]:
    """(whether any option forces, the positional arguments) of a git push."""
    positional: list[str] = []
    skip = False
    for arg in args:
        if skip:
            skip = False
        elif arg in _PUSH_VALUE_OPTS:
            skip = True
        elif arg == "--force" or arg.startswith(("--force-with-lease", "--force-if-includes")):
            return True, positional
        elif arg.startswith("-") and not arg.startswith("--") and "f" in arg[1:]:
            return True, positional
        elif not arg.startswith("-"):
            positional.append(arg)
    return False, positional


def force_block(tokens: list[str], cwd: Path | None) -> str | None:
    """Deny a git push that forces: a force option or a +refspec after the remote."""
    parsed = git_args(tokens, cwd)
    if parsed is None or parsed[0] != "push":
        return None
    forced, positional = _push_parts(parsed[1])
    if forced or any(spec.startswith("+") for spec in positional[1:]):
        return FORCE_REASON
    return None


# ---------- default branch (AD-11) ----------

def current_branch(workdir: Path) -> str | None:
    """The checked-out branch, also on an unborn branch; None when detached."""
    try:
        out = subprocess.run(
            ["git", "-C", str(workdir), "symbolic-ref", "--short", "-q", "HEAD"],
            capture_output=True, text=True, timeout=5, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def push_targets(args: list[str], branch: str | None) -> list[str] | None:
    """Destination branches a push names, or None when it names none (pushes the current)."""
    positional: list[str] = []
    skip = False
    for arg in args:
        if skip:
            skip = False
        elif arg in _PUSH_VALUE_OPTS:
            skip = True
        elif arg in ("--all", "--mirror", "--branches"):
            return ["*"]
        elif not arg.startswith("-"):
            positional.append(arg)
    if len(positional) < 2:
        return None
    targets = []
    for spec in positional[1:]:
        src, _, dst = spec.lstrip("+").partition(":")
        name = dst or src
        if name == "HEAD":
            name = branch or "HEAD"
        targets.append(name.removeprefix("refs/heads/"))
    return targets


def branch_block(ctx: Context, tokens: list[str], cwd: Path | None) -> str | None:
    parsed = git_args(tokens, cwd)
    if parsed is None or parsed[0] not in ("commit", "push"):
        return None
    sub, args, workdir = parsed
    branch = current_branch(workdir) if workdir is not None else None
    targets = push_targets(args, branch) if sub == "push" else None
    changed = [branch] if targets is None else targets
    hit = next((name for name in setup_commit.trunks(ctx) if name in changed or "*" in changed), None)
    return BRANCH_REASON.format(branch=hit) if hit else None


# ---------- rm outside the repo (AD-11) ----------

def rm_targets(tokens: list[str]) -> list[str] | None:
    """Targets of an rm that uses -r or -f, else None."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    if command_name(words) != "rm":
        return None
    forceful, targets, options_done = False, [], False
    for word in words[1:]:
        if options_done or not word.startswith("-") or word == "-":
            targets.append(word)
        elif word == "--":
            options_done = True
        elif word in ("--recursive", "--force") or (
            not word.startswith("--") and set(word[1:]) & set("rRf")
        ):
            forceful = True
    return targets if forceful else None


def git_toplevel(cwd: Path) -> Path | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(out.stdout.strip()).resolve() if out.stdout.strip() else None


def allowed_roots(ctx: Context, cwd: Path) -> tuple[list[Path], list[Path]]:
    """(repo roots where the root itself is allowed, temp roots needing a child path)."""
    repos = [ctx.project.resolve(), ctx.state.parent.resolve()]
    top = git_toplevel(cwd)
    if top is not None:
        repos.append(top)
    temps = {Path(tempfile.gettempdir()).resolve(), *(Path(t) for t in TEMP_ROOTS)}
    temps |= {t.resolve() for t in list(temps)}
    return repos, sorted(temps)


def outside(path: Path, repos: list[Path], temps: list[Path]) -> bool:
    if any(path == repo or path.is_relative_to(repo) for repo in repos):
        return False
    return not any(path != temp and path.is_relative_to(temp) for temp in temps)


def rm_block(ctx: Context, tokens: list[str], cwd: Path | None, base: Path) -> str | None:
    """Deny rm -r/-f on a path outside the repo and temp. ~, $HOME and $PWD are expanded and a
    glob stands for a child of its literal directory; other expansions are skipped."""
    targets = rm_targets(tokens)
    if not targets:
        return None
    roots: tuple[list[Path], list[Path]] | None = None
    for token in targets:
        text = expand(token, cwd)
        if not resolvable(text):
            continue  # the shell expands it; the guard cannot know the real target
        path = absolute(glob_child(text), cwd)
        if path is None:
            continue
        roots = roots or allowed_roots(ctx, cwd or base)
        if outside(path.resolve(strict=False), *roots):
            return RM_REASON.format(path=token)
    return None


# ---------- event dispatch ----------

def destructive_block(rules: list[dict], tokens: list[str]) -> str | None:
    text = " ".join(tokens)
    for rule in rules:
        if re.search(str(rule.get("pattern", "")), text):
            return str(rule.get("instead") or "Use a non-destructive alternative.")
    return None


def _without_words(command: str) -> str:
    """The command without the words it gives to factory assume, strike or intent append, or to gh as the body of a pull
    request or an issue: no shell reads them, so "; git push --force stays off" in an assumption is no push. Only calls that
    lead the command count, one after the other: below any other line the guard cannot know what reads a line, so from
    there all of it is commands."""
    kept, lines = [], command.split("\n")
    while lines:
        head = _READER.fullmatch(lines[0])
        if lines[0].strip() and (not head or head[3] not in lines[1:]):
            break
        kept.append(head[1] if head else lines[0])
        lines = lines[lines.index(head[3], 1) + 1 if head else 1:]
    return "\n".join(kept + lines)


def bash_decision(ctx: Context, command: str, cwd: Path, host: str | None = None) -> str | None:
    steps = nested(with_cwd(segments(_without_words(command)), cwd))
    reason = protect.bash_block(ctx, steps) or next(filter(None, (force_block(t, c) for t, c in steps)), None)
    reason = reason or guard_unattended.block(ctx, steps, host)
    if reason:
        return reason  # none needs config to deny, so a broken overrides.toml cannot switch them off
    effective = config.load(ctx)
    guard_cfg = effective.get("guard", {})
    for tokens, step_cwd in steps:
        reason = destructive_block(guard_cfg.get("destructive", []), tokens)
        if not reason and guard_cfg.get("protect_default_branch", True):
            reason = branch_block(ctx, tokens, step_cwd)
        if not reason and guard_cfg.get("rm_outside_repo", True):
            reason = rm_block(ctx, tokens, step_cwd, cwd)
        if reason:
            return reason
    return None


def decide(ctx: Context, event: dict[str, Any]) -> str | None:
    """The deny reason for one PreToolUse event, or None to stay silent."""
    tool = event.get("tool_name")
    tool_input = event.get("tool_input") or {}
    cwd = Path(event.get("cwd") or ctx.project)
    if tool in FILE_TOOLS:
        target = tool_input.get("file_path") or tool_input.get("notebook_path")
        path = absolute(expand(str(target), cwd), cwd) if target else None
        return protect.protected_block(ctx, path) if path is not None else None
    if tool == "Bash":
        command = tool_input.get("command")
        host = str(event.get("session_id") or "") or None  # a subagent's hooks carry the main session's id
        return bash_decision(ctx, command, cwd, host) if isinstance(command, str) else None
    return None


def _cmd_guard(args: argparse.Namespace, ctx: Context) -> dict[str, Any] | None:
    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
        if not isinstance(event, dict):
            return None
        reason = decide(ctx, event)
    except _FAULTS as exc:
        sys.stderr.write(f"factory guard: internal error, staying silent: {exc}\n")
        return None
    return deny(reason) if reason else None


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("guard", help="PreToolUse hook: read an event on stdin, deny or stay silent")
    parser.set_defaults(func=_cmd_guard)

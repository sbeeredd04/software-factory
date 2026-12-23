"""Where each command of a compound command works: its folder and the branch it finds there (ARCHITECTURE.md AD-11).

The guard judges a command before the shell runs any of it, so it follows a literal cd, git switch and git checkout. The
switch has surely worked only for what stands behind it and `&&`. Behind `;`, a new line or a pipe it may have failed, so
the branch from before counts as well. Where the target cannot be read ($VAR, `...`) the branch checked out counts.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from factory_cli.shell import Segment, absolute, command_name, command_words, git_args, inner, negated, resolvable, segments

NEST_DEPTH = 4
World = frozenset[tuple[str, "str | None", "str | None"]]  # (checkout, its branch, the one before) of each one switched
Worlds = frozenset[World]  # every state the commands before may have left
Step = tuple[list[str], "Path | None", Worlds]
AS_IS: Worlds = frozenset({frozenset()})
_NEW = re.compile(r"-[a-zA-Z]*?[bBcC](.*)|--(?:(?:force-)?create|orphan)(?:=(.*))?")
_DETACH = re.compile(r"--detach|-[a-zA-Z]*d[a-zA-Z]*")
_PUSH_VALUE_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def ask_git(where: Path | None, *args: str) -> str | None:
    """What a git command that only reads prints; None without an answer."""
    if where is None:
        return None
    try:
        done = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None


def _here(world: World, where: Path | None) -> tuple[str, str | None, str | None]:
    """The world's entry for the checkout at where; as git tells it when no command before switched it."""
    checkout = (ask_git(where, "rev-parse", "--show-toplevel") if world else None) or str(where)
    return next((entry for entry in world if entry[0] == checkout),
                (checkout, ask_git(where, "symbolic-ref", "--short", "-q", "HEAD"), None))


def _is_branch(where: Path | None, name: str) -> bool:
    """name is a branch here, or one of a remote that git checkout makes a branch here from."""
    listed = ask_git(where, "for-each-ref", "--format=%(refname)", f"refs/heads/{name}", f"refs/remotes/*/{name}") or ""
    return any(ref == f"refs/heads/{name}" or ref.split("/", 3)[3:] == [name] and ref.startswith("refs/remotes/")
               for ref in listed.splitlines())


def _target(world: World, sub: str, args: list[str], where: Path | None) -> str | None:
    """The branch this git switch or git checkout goes to; "" for none (a detached HEAD), None when it stays."""
    plain = [arg for arg in args if not arg.startswith("-") or arg == "-"]
    made = next((found[1] or found[2] or "".join(args[i + 1:i + 2]) for i, arg in enumerate(args)
                 if (found := _NEW.fullmatch(arg))), None)
    if made:
        return made
    if "--" in args[:-1] or sub == "checkout" and len(plain) > 1:
        return None  # files
    if any(_DETACH.fullmatch(arg) for arg in args):
        return ""
    if plain == ["-"]:
        return _here(world, where)[2] or ask_git(where, "rev-parse", "--abbrev-ref", "@{-1}")
    if plain and ("-t" in args or "--track" in args):
        return plain[0].partition("/")[2]
    return plain[0] if plain and (sub == "switch" or not resolvable(plain[0]) or _is_branch(where, plain[0])) else None


def _switched(world: World, sub: str, args: list[str], where: Path | None) -> World:
    """world after this git switch or git checkout worked."""
    target = _target(world, sub, args, where)
    if target is None:
        return world
    checkout = ask_git(where, "rev-parse", "--show-toplevel") or str(where)
    others = frozenset(entry for entry in world if entry[0] != checkout)
    return others | {(checkout, target or None, _here(world, where)[1])} if resolvable(target) else others


def _after(worlds: Worlds, tokens: list[str], cwd: Path | None) -> Worlds:
    """worlds after the command worked."""
    sub, args, where = git_args(tokens, cwd) or ("", [], None)
    if sub not in ("switch", "checkout"):
        return worlds
    return frozenset(_switched(world, sub, args, where) for world in worlds)


def _cd(args: list[str], cwd: Path | None) -> Path | None:
    """The folder after a cd or pushd; None when its target is expanded ($VAR, `...`, cd -)."""
    target = next((arg for arg in args if not arg.startswith("-") or arg == "-"), "~")
    return None if target == "-" or "$" in target or "`" in target else absolute(target, cwd)


def _walk(parts: list[Segment], cwd: Path | None, worlds: Worlds, depth: int) -> tuple[list[Step], Worlds, Worlds]:
    """(the steps, the worlds when the last command worked, those when it failed)."""
    steps: list[Step] = []
    worked, failed = worlds, frozenset()
    folders = {(): cwd}  # per ( ) group: a cd inside one ends with it
    for tokens in parts:
        cwd = next(folders[tokens.group[:n]] for n in range(len(tokens.group), -1, -1) if tokens.group[:n] in folders)
        start = {"&&": worked, "||": failed}.get(tokens.behind, worked | failed)
        words = command_words(tokens)
        if command_name(words) in ("cd", "pushd"):
            folders[tokens.group] = _cd(words[1:], cwd)
        else:
            steps.append((tokens, cwd, start))
        then, stays = _after(start, tokens, cwd), start
        body = inner(tokens) if depth else None
        if body:
            more, then, broke = _walk(segments(body), cwd, start, depth - 1)
            steps, stays = steps + more, start | broke
        if negated(tokens):
            then, stays = stays, then
        worked = worked | then if tokens.behind == "||" else then
        failed = failed | stays if tokens.behind in ("&&", "||") else stays
    return steps, worked, failed


def follow(command: str, cwd: Path | None) -> list[Step]:
    """Every command of a compound one with the folder and the worlds it runs in, also those that a shell -c body or
    an eval holds, so that the guard's rules see `bash -c 'git merge x'` as the merge it is."""
    return _walk(segments(command), cwd, AS_IS, NEST_DEPTH)[0]


def push_specs(args: list[str]) -> list[str]:
    """What a push names after the remote."""
    valued = [arg in _PUSH_VALUE_OPTS for arg in args]
    return [arg for i, arg in enumerate(args) if not arg.startswith("-") and not (i and valued[i - 1])][1:]


def _push_targets(args: list[str], branch: str | None) -> list[str | None]:
    """The branches a push changes on the remote, "*" for all of them; the current one when it names none."""
    if {"--all", "--mirror", "--branches"}.intersection(args):
        return ["*"]
    named = [dst or src for src, _, dst in (spec.lstrip("+").partition(":") for spec in push_specs(args))]
    return [(branch or name) if name == "HEAD" else name.removeprefix("refs/heads/") for name in named] or [branch]


def changed(parsed: tuple[str, list[str], Path | None], worlds: Worlds) -> set[str | None]:
    """The branches that a commit, merge or push may change; None stands for one that cannot be told, "*" for all."""
    sub, args, where = parsed
    on = {_here(world, where)[1] for world in worlds}
    return {name for branch in on for name in _push_targets(args, branch)} if sub == "push" else on

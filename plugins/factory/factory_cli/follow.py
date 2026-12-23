"""Where each command of a compound command works: its folder and the branch it finds there (ARCHITECTURE.md AD-11).

The guard judges a command before the shell runs any of it, so it follows a literal cd, git switch, git checkout and
git rebase <upstream> <branch>. The switch has surely worked only for what stands behind it and `&&`, or then or do. Behind
`;`, a new line or a pipe it may have failed, so the branch from before counts as well. Where the target cannot be read
($VAR, `...`) the branch checked out counts.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from factory_cli.shell import (
    Segment, absolute, command_name, command_words, git_args, inner, loop, negated, operands, option_value, resolvable, segments,
)

NEST_DEPTH = 4
LOOP_PASSES = 64  # beyond so many the variable of a for stays unread
World = frozenset[tuple[str, "str | None", "str | None"]]  # (checkout, its branch, the one before) of each one switched
Worlds = frozenset[World]  # every state the commands before may have left
Step = tuple[list[str], "Path | None", Worlds]
AS_IS: Worlds = frozenset({frozenset()})
_DETACH = re.compile(r"--detach|-[a-zA-Z]*d[a-zA-Z]*")
_VALUED = {  # the options of a git command that take the next word as their value
    "push": {"-o", "--push-option", "--repo", "--receive-pack", "--exec"},
    "fetch": {"-o", "--server-option", "--depth", "--deepen", "--shallow-since", "--shallow-exclude", "--upload-pack", "--refmap", "-j",
              "--jobs", "--negotiation-tip", "-s", "--strategy", "-X", "--strategy-option"},  # and pull
    "rebase": {"--onto", "-s", "--strategy", "-X", "--strategy-option", "-x", "--exec"},
    "update-ref": {"-m"},
}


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
    """The branch this git switch, checkout or rebase goes to; "" for none (a detached HEAD), None when it stays."""
    if sub == "rebase":
        return _rebased(args)
    plain = [arg for arg in args if not arg.startswith("-") or arg == "-"]
    made = option_value(args, "bBcC", "--create", "--force-create", "--orphan")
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
    """world after this git switch, checkout or rebase worked."""
    target = _target(world, sub, args, where)
    if target is None:
        return world
    checkout = ask_git(where, "rev-parse", "--show-toplevel") or str(where)
    others = frozenset(entry for entry in world if entry[0] != checkout)
    return others | {(checkout, target or None, _here(world, where)[1])} if resolvable(target) else others


def _after(worlds: Worlds, tokens: list[str], cwd: Path | None) -> Worlds:
    """worlds after the command worked."""
    sub, args, where = git_args(tokens, cwd) or ("", [], None)
    if sub not in ("switch", "checkout", "rebase"):
        return worlds
    return frozenset(_switched(world, sub, args, where) for world in worlds)


def _cd(args: list[str], cwd: Path | None) -> Path | None:
    """The folder after a cd or pushd; None when its target is expanded ($VAR, `...`, cd -)."""
    target = next((arg for arg in args if not arg.startswith("-") or arg == "-"), "~")
    return None if target == "-" or "$" in target or "`" in target else absolute(target, cwd)


def _passes(tokens: list[str], loops: dict[str, list[str]]) -> list[list[str]]:
    """The command once for each word that a for around it puts in the place of its variable."""
    passes = [tokens]
    for name, words in loops.items():
        used = re.compile(rf"\$(?:{re.escape(name)}(?![A-Za-z0-9_])|\{{{re.escape(name)}\}})")
        if words and any(map(used.search, tokens)) and len(passes) * len(words) <= LOOP_PASSES:
            passes = [[used.sub(lambda _found, word=word: word, token) for token in one] for one in passes for word in words]
    return passes


def _walk(parts: list[Segment], cwd: Path | None, worlds: Worlds, depth: int,
          loops: dict[str, list[str]]) -> tuple[list[Step], Worlds, Worlds]:
    """(the steps, the worlds when the last command worked, those when it failed)."""
    steps: list[Step] = []
    worked, failed = worlds, frozenset()
    folders = {(): cwd}  # per ( ) group: a cd inside one ends with it
    for tokens in parts:
        cwd = next(folders[tokens.group[:n]] for n in range(len(tokens.group), -1, -1) if tokens.group[:n] in folders)
        start = {"&&": worked, "||": failed}.get(tokens.behind, worked | failed)
        loops.update([found] if (found := loop(tokens)) else [])
        passes = _passes(tokens, loops)
        words = command_words(passes[0] if len(passes) == 1 else tokens)
        if command_name(words) in ("cd", "pushd"):
            folders[tokens.group] = _cd(words[1:], cwd)
        else:
            steps += [(one, cwd, start) for one in passes]
        then, stays = frozenset(world for one in passes for world in _after(start, one, cwd)), start
        body = inner(tokens) if depth else None
        if body:
            more, then, broke = _walk(segments(body), cwd, start, depth - 1, loops)
            steps, stays = steps + more, start | broke
        if negated(tokens):
            then, stays = stays, then
        worked = worked | then if tokens.behind == "||" else then
        failed = failed | stays if tokens.behind in ("&&", "||") else stays
    return steps, worked, failed


def follow(command: str, cwd: Path | None) -> list[Step]:
    """Every command of a compound one with the folder and the worlds it runs in, also those that a shell -c body or
    an eval holds, so that the guard's rules see `bash -c 'git merge x'` as the merge it is. In a for loop a command
    counts once for each word."""
    return _walk(segments(command), cwd, AS_IS, NEST_DEPTH, {})[0]


def push_specs(args: list[str]) -> list[str]:
    """What a push names after the remote."""
    return operands(args, _VALUED["push"])[1:]


def _rebased(args: list[str]) -> str | None:
    """The branch that git rebase <upstream> <branch> goes to and moves; None for the one checked out."""
    plain = operands(args, _VALUED["rebase"])
    return next(iter(plain[0 if "--root" in args else 1:]), None)


def _rebasing(where: Path | None) -> str | None:
    """The branch that a rebase under way will move: HEAD stands on none until it ends, or is called off."""
    for folder in ("rebase-merge", "rebase-apply"):
        kept = ask_git(where, "rev-parse", "--git-path", f"{folder}/head-name")
        if where and kept and (where / kept).is_file():
            return (where / kept).read_text(encoding="utf-8").strip().removeprefix("refs/heads/")
    return None


def _forced(args: list[str]) -> list[str]:
    """What git branch moves, renames or deletes; HEAD for the one checked out."""
    plain = operands(args, set())
    flags = {arg[2] for arg in args if arg in ("--delete", "--move", "--copy", "--force")}
    flags.update(letter for arg in args if arg[:1] == "-" and arg[1:].isalpha() for letter in arg[1:].lower())
    if "d" in flags:
        return plain
    if "m" in flags:
        return plain if len(plain) > 1 else ["HEAD", *plain]
    return plain[-1:] if "c" in flags else plain[:1] if "f" in flags else []


def moved(parsed: tuple[str, list[str], Path | None], worlds: Worlds) -> set[str | None]:
    """The branches a git command moves, here or on the remote, read from git's own grammar. None stands for one that
    cannot be told, "*" for all. The one place that answers it: every rule about a branch asks here."""
    sub, args, where = parsed
    refs: list[str] = []
    if sub in ("commit", "merge", "cherry-pick", "reset", "revert", "am"):
        refs = ["HEAD"]
    elif sub == "rebase":
        refs = [_rebased(args) or "HEAD"]
    elif sub == "push":
        pushed = [spec.lstrip("+").partition(":") for spec in push_specs(args)]
        refs = ["*"] if {"--all", "--mirror", "--branches"}.intersection(args) else [dst or src or "*" for src, _, dst in pushed] or ["HEAD"]
    elif sub in ("fetch", "pull"):
        specs = operands(args, _VALUED["fetch"])[1:]
        refs = [*(["HEAD"] if sub == "pull" else []), *(dst for _, _, dst in (spec.partition(":") for spec in specs) if dst)]
    elif sub == "branch":
        refs = _forced(args)
    elif sub in ("switch", "checkout"):
        refs = [option_value(args, "BC", "--force-create") or ""]
    elif sub == "worktree" and args[:1] == ["add"]:
        refs = [option_value(args, "bB") or ""]
    elif sub == "update-ref":
        if "--stdin" in args:
            return {None}
        refs = operands(args, _VALUED["update-ref"])[:1]
    named: set[str | None] = {ref.removeprefix("refs/").removeprefix("heads/") for ref in refs if ref not in ("HEAD", "@", "")}
    if not {"HEAD", "@"}.intersection(refs):
        return named
    on = {_here(world, where)[1] for world in worlds}
    return named | ({name or _rebasing(where) for name in on} if sub == "rebase" else on)

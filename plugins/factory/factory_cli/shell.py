"""Shell command parsing for the guard (ARCHITECTURE.md AD-11): tokens, segments, git subcommands, and the
few expansions the guard can resolve. follow.py says where each segment runs.

This never runs the command. Anything the shell would expand in a way the guard
cannot know ($VAR, `...`, brace expansion) is left for the caller to skip.
"""

from __future__ import annotations

import os
import re
import shlex
from pathlib import Path

_SEPARATORS = re.compile(r"&&|\|\||[;&|()]")
WRAPPERS = {"sudo", "command", "env", "nohup", "time", "exec", "builtin"}
GLOB_CHARS = ("*", "?", "[")
UNRESOLVABLE = ("$", "`", "{")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
WRAPPER_VALUE_OPTS = {"-u", "--unset", "-C", "--chdir", "-g", "--group", "--user"}  # env -u NAME, sudo -u USER
_OPERATOR_CHARS = set("<>&|")
_GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_VAR_RE = re.compile(r"\$(?:\{(HOME|PWD)\}|(HOME|PWD)(?![A-Za-z0-9_]))")
_GLOB_CHILD = ".factory-guard-glob-child"


class Segment(list[str]):
    """The tokens of one command."""

    behind = ";"  # what stands between it and the one before: "&&", "||", or ";" for anything else
    group: tuple[int, ...] = ()  # the ( ) groups it stands in, each by its number


def tokenize(command: str) -> list[str]:
    """Shell-like tokens with operators split out; falls back to whitespace on bad quoting."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def segments(command: str) -> list[Segment]:
    """Split a compound command on && || ; | & ( ) and newlines."""
    result: list[Segment] = []
    current, behind, group, opened = Segment(), "", (), 0
    for line in command.replace("\\\n", " ").splitlines():
        for token in [*tokenize(line), "\n"]:
            if token != "\n" and not (token and set(token) <= set(";&|()")):
                current.append(token)
                continue
            if current:
                current.behind, current.group = behind or ";", group
                result.append(current)
                current, behind = Segment(), ""
            for mark in _SEPARATORS.findall(token):
                if mark == "(":
                    opened += 1
                    group = (*group, opened)
                elif mark == ")":
                    group = group[:-1]
                else:
                    behind = mark if mark in ("&&", "||") else ";"
    return result


def is_operator(token: str) -> bool:
    return bool(token) and set(token) <= _OPERATOR_CHARS


def unredirected(tokens: list[str]) -> list[str]:
    """tokens less every redirection: its number, its mark and its file."""
    marks = [is_operator(token) for token in tokens]
    return [token for i, token in enumerate(tokens) if not marks[i] and not (i and marks[i - 1])
            and not (token.isdigit() and any(marks[i + 1:i + 2]))]


def strip_prefix(tokens: list[str]) -> list[str]:
    """Drop leading VAR=value assignments and wrappers such as sudo or env."""
    index, wrapped = 0, False
    while index < len(tokens):
        token = tokens[index]
        if _ASSIGN_RE.match(token) or token in WRAPPERS:
            index += 1
            wrapped = wrapped or token in WRAPPERS
        elif wrapped and token.startswith("-"):
            index += 2 if token in WRAPPER_VALUE_OPTS else 1
        else:
            break
    return tokens[index:]


def command_words(tokens: list[str]) -> list[str]:
    """The command in command position and its arguments."""
    return strip_prefix(unredirected(tokens))


def command_name(tokens: list[str]) -> str:
    return Path(tokens[0]).name if tokens else ""


def absolute(token: str, cwd: Path | None) -> Path | None:
    """Absolute path for a token, or None when it is relative and the cwd is unknown."""
    path = Path(token).expanduser()
    if path.is_absolute():
        return path
    return cwd / path if cwd is not None else None


SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
_XARGS_VALUE_OPTS = {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "-J", "-R", "-S"}


def inner(tokens: list[str]) -> str | list[str] | None:
    """The body of `bash -c BODY` (a string) or the command xargs runs (tokens), else None."""
    found = command_words(tokens)
    name = command_name(found)
    if name in SHELLS:
        flagged = False
        for word in found[1:]:
            if word.startswith("-") and not word.startswith("--"):
                flagged = flagged or "c" in word[1:]
            elif flagged:
                return word
        return None
    if name == "xargs":
        index = 1
        while index < len(found) and found[index].startswith("-"):
            index += 2 if found[index] in _XARGS_VALUE_OPTS else 1
        return found[index:] or None
    return None


def git_args(tokens: list[str], cwd: Path | None) -> tuple[str, list[str], Path | None] | None:
    """(subcommand, its args, git working dir) for a git segment, else None."""
    found = command_words(tokens)
    if command_name(found) != "git":
        return None
    index, workdir = 1, cwd
    while index < len(found) and found[index].startswith("-"):
        option = found[index]
        if option in _GIT_VALUE_OPTS and index + 1 < len(found):
            if option == "-C":
                workdir = absolute(found[index + 1], workdir)
            index += 2
        else:
            index += 1
    if index >= len(found):
        return None
    return found[index], found[index + 1:], workdir


def expand(token: str, cwd: Path | None) -> str:
    """Expand a leading ~, and $HOME, ${HOME}, $PWD and ${PWD}; leave anything else."""
    home = os.environ.get("HOME", "")
    if home and (token == "~" or token.startswith("~/")):
        token = home + token[1:]

    def value(match: re.Match[str]) -> str:
        name = match.group(1) or match.group(2)
        if name == "HOME" and home:
            return home
        if name == "PWD" and cwd is not None:
            return str(cwd)
        return match.group(0)

    return _VAR_RE.sub(value, token)


def resolvable(text: str) -> bool:
    return not any(mark in text for mark in UNRESOLVABLE)


def glob_prefix(text: str) -> tuple[str, bool]:
    """(the literal directory part before the first glob char, whether there was a glob)."""
    cut = min((text.index(c) for c in GLOB_CHARS if c in text), default=-1)
    if cut < 0:
        return text, False
    head, slash, _ = text[:cut].rpartition("/")
    if slash and not head:
        return "/", True
    return (head or "."), True


def glob_child(text: str) -> str:
    """A path standing for what a glob matches: a child of its literal directory."""
    directory, globbed = glob_prefix(text)
    return str(Path(directory) / _GLOB_CHILD) if globbed else text

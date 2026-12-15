"""Shell command parsing for the guard (ARCHITECTURE.md AD-11): tokens, segments, the cwd each
segment runs in, git subcommands, and the few expansions the guard can resolve.

This never runs the command. Anything the shell would expand in a way the guard
cannot know ($VAR, `...`, brace expansion) is left for the caller to skip.
"""

from __future__ import annotations

import os
import re
import shlex
from pathlib import Path

SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;", "(", ")"}
WRAPPERS = {"sudo", "command", "env", "nohup", "time", "exec", "builtin"}
GLOB_CHARS = ("*", "?", "[")
UNRESOLVABLE = ("$", "`", "{")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
WRAPPER_VALUE_OPTS = {"-u", "--unset", "-C", "--chdir", "-g", "--group", "--user"}  # env -u NAME, sudo -u USER
_OPERATOR_CHARS = set("<>&|")
_GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_VAR_RE = re.compile(r"\$(?:\{(HOME|PWD)\}|(HOME|PWD)(?![A-Za-z0-9_]))")
_GLOB_CHILD = ".factory-guard-glob-child"

Step = tuple[list[str], "Path | None"]


def tokenize(command: str) -> list[str]:
    """Shell-like tokens with operators split out; falls back to whitespace on bad quoting."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def segments(command: str) -> list[list[str]]:
    """Split a compound command on && || ; | & and newlines into token lists."""
    result: list[list[str]] = []
    for line in command.splitlines():
        current: list[str] = []
        for token in tokenize(line):
            if token in SEPARATORS:
                if current:
                    result.append(current)
                current = []
            else:
                current.append(token)
        if current:
            result.append(current)
    return result


def is_operator(token: str) -> bool:
    return bool(token) and set(token) <= _OPERATOR_CHARS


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


def command_name(tokens: list[str]) -> str:
    return Path(tokens[0]).name if tokens else ""


def absolute(token: str, cwd: Path | None) -> Path | None:
    """Absolute path for a token, or None when it is relative and the cwd is unknown."""
    path = Path(token).expanduser()
    if path.is_absolute():
        return path
    return cwd / path if cwd is not None else None


def with_cwd(parts: list[list[str]], cwd: Path | None) -> list[Step]:
    """Pair each segment with the cwd it runs in, following literal cd and pushd.

    A cd to an expanded target ($VAR, `...`, cd -) makes the cwd unknown (None).
    """
    steps: list[Step] = []
    current: Path | None = cwd
    for tokens in parts:
        words = strip_prefix(tokens)
        if command_name(words) not in ("cd", "pushd"):
            steps.append((tokens, current))
            continue
        args = [w for w in words[1:] if not w.startswith("-") or w == "-"]
        target = args[0] if args else "~"
        if target == "-" or "$" in target or "`" in target:
            current = None
        else:
            current = absolute(target, current)
    return steps


SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
_XARGS_VALUE_OPTS = {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "-J", "-R", "-S"}
NEST_DEPTH = 4


def _inner(tokens: list[str]) -> str | list[str] | None:
    """The body of `bash -c BODY` (a string) or the command xargs runs (tokens), else None."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    name = command_name(words)
    if name in SHELLS:
        flagged = False
        for word in words[1:]:
            if word.startswith("-") and not word.startswith("--"):
                flagged = flagged or "c" in word[1:]
            elif flagged:
                return word
        return None
    if name == "xargs":
        index = 1
        while index < len(words) and words[index].startswith("-"):
            index += 2 if words[index] in _XARGS_VALUE_OPTS else 1
        return words[index:] or None
    return None


def nested(steps: list[Step], depth: int = NEST_DEPTH) -> list[Step]:
    """steps plus, recursively, the steps of every shell -c body and xargs command they run, so
    the guard's rules see `bash -c 'git merge x'` as the merge it is."""
    found: list[Step] = []
    for tokens, cwd in steps:
        found.append((tokens, cwd))
        inner = _inner(tokens) if depth > 0 else None
        if isinstance(inner, str):
            found += nested(with_cwd(segments(inner), cwd), depth - 1)
        elif inner:
            found += nested([(inner, cwd)], depth - 1)
    return found


def git_args(tokens: list[str], cwd: Path | None) -> tuple[str, list[str], Path | None] | None:
    """(subcommand, its args, git working dir) for a git segment, else None."""
    words = strip_prefix([t for t in tokens if not is_operator(t)])
    if command_name(words) != "git":
        return None
    index, workdir = 1, cwd
    while index < len(words) and words[index].startswith("-"):
        option = words[index]
        if option in _GIT_VALUE_OPTS and index + 1 < len(words):
            if option == "-C":
                workdir = absolute(words[index + 1], workdir)
            index += 2
        else:
            index += 1
    if index >= len(words):
        return None
    return words[index], words[index + 1:], workdir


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

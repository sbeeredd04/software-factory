"""Shell command parsing for the guard (ARCHITECTURE.md AD-11): tokens, segments, git subcommands, and the
few expansions the guard can resolve. follow.py says where each segment runs.

This never runs the command. Anything the shell would expand in a way the guard
cannot know ($VAR, `...`, brace expansion) is left for the caller to skip.
"""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Iterator
from pathlib import Path

_SEPARATORS = re.compile(r"&&|\|\||[;&|()]")
_XARGS_VALUES = {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "-J", "-R", "-S", "--max-args", "--max-procs", "--delimiter", "--arg-file"}
_TIMEOUT_VALUES = {"-s", "--signal", "-k", "--kill-after"}
WRAPPERS = {  # a program that runs the command behind it, with its options that take the next word as their value
    "sudo": {"-u", "--user", "-g", "--group", "-C", "-D", "--chdir", "-h", "--host", "-p", "--prompt", "-R", "-r", "-t", "-T", "-U"},
    "doas": {"-u", "-C"}, "env": {"-u", "--unset", "-C", "--chdir"}, "setpriv": set(), "command": set(), "builtin": set(),
    "exec": {"-a"}, "nohup": set(), "time": {"-f", "--format", "-o", "--output"}, "setsid": set(),
    "timeout": _TIMEOUT_VALUES, "gtimeout": _TIMEOUT_VALUES, "nice": {"-n", "--adjustment"},
    "ionice": {"-c", "--class", "-n", "--classdata"}, "stdbuf": {"-i", "--input", "-o", "--output", "-e", "--error"},
    "caffeinate": {"-t", "-w"}, "watch": {"-n", "--interval", "-q", "--equexit"}, "xargs": _XARGS_VALUES,
}
KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do", "!", "{"}  # shell words that a command may stand behind
_HEADERS = {"for", "select", "case"}  # up to the next do or in, nothing on the line is a command
_BRANCHES = {"then": "&&", "do": "&&", "else": "||", "elif": "||"}  # what each says of the command before it
GLOB_CHARS = ("*", "?", "[")
UNRESOLVABLE = ("$", "`", "{")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_OPERATOR_CHARS = set("<>&|")
_GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_VAR_RE = re.compile(r"\$(?:\{(HOME|PWD)\}|(HOME|PWD)(?![A-Za-z0-9_]))")
_GLOB_CHILD = ".factory-guard-glob-child"
# One piece of a command: a quoted text counts whole, also over several lines and with a $(...) in it.
_PIECE = re.compile(r"""(?P<goes_on>\\\n)|(?P<comment>(?<![^\s;&|()])\#[^\n]*)|(?P<end>\n)|\\.|'[^']*'
                    |"(?>(?:\\.|\$\((?:[^()]|\([^()]*\))*\)|[^"\\])*)"|.""", re.DOTALL | re.VERBOSE)
_HEREDOC = re.compile(r"<<(-?)[ \t]*['\"\\]?([\w.-]+)")


class Segment(list[str]):
    """The tokens of one command."""

    behind = ";"  # when it runs: "&&" if the one before worked (also behind then and do), "||" if it failed, ";" either way
    group: tuple[int, ...] = ()  # the ( ) groups it stands in, each by its number


def may_pipe(command: str) -> bool:
    """Conservative for shell expressions. Ignore quoted data, escapes, comments, || and >|."""
    if "|" not in command:
        return False
    parts = []
    for piece in _PIECE.finditer(command):
        text = piece[0]
        if piece["comment"] and "|" in text and "\\" in command[:piece.start()]:
            return True  # An escaped separator can make # part of a filename.
        if text.startswith('"') and "|" in text and ("$(" in text or "`" in text):
            return True  # A double-quoted command substitution still runs.
        if not piece["goes_on"]:
            parts.append(text if len(text) == 1 else " ")
    plain = "".join(parts)
    return re.search(r"(?<![>|])\|(?!\|)", plain) is not None


def tokenize(command: str) -> list[str]:
    """Shell-like tokens with operators split out; falls back to whitespace on bad quoting."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def _lines(command: str) -> Iterator[str]:
    """The lines of a command, without comments. One goes on behind a backslash and inside quotes, so a message of several
    lines is one word. In a heredoc a quote mark opens nothing, so each of its lines stands alone."""
    while command:
        line, at = "", 0
        for piece in _PIECE.finditer(command):
            at = piece.end()
            if piece["end"]:
                break
            line += " " if piece["goes_on"] else "" if piece["comment"] else piece[0]
        yield line
        command = command[at:]
        for tabs, mark in _HEREDOC.findall(line):
            end = re.search((r"^\t*" if tabs else "^") + re.escape(mark) + "$", command, re.MULTILINE)
            if end:
                yield from command[:end.start()].replace("\\\n", " ").split("\n")
                command = command[end.end():]


def segments(command: str) -> list[Segment]:
    """Split a compound command on && || ; | & ( ) and newlines."""
    result: list[Segment] = []
    current, behind, group, opened = Segment(), "", (), 0
    for line in _lines(command):
        for token in [*tokenize(line), None]:
            if token is not None and not (token and set(token) <= set(";&|()")):
                current.append(token)
                continue
            if token is None and KEYWORDS.issuperset(current):
                continue  # nothing yet, or a then or do whose command stands on the next line
            if current:
                current.behind, current.group = _BRANCHES.get(current[0], behind or ";"), group
                result.append(current)
                current, behind = Segment(), ""
            for mark in _SEPARATORS.findall(token or ""):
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


def _takes_next(option: str, valued: set[str]) -> bool:
    """Its value is the next word: --user, -u, or the last letter of -nu, but not -uroot."""
    if option.startswith("--"):
        return option in valued
    return next((i for i, letter in enumerate(option, 1) if f"-{letter}" in valued), None) == len(option)


def operands(args: list[str], valued: set[str]) -> list[str]:
    """The arguments that are neither an option nor the value of one."""
    found, index = [], 0
    while index < len(args) and args[index] != "--":
        if args[index].startswith("-"):
            index += _takes_next(args[index], valued)
        else:
            found.append(args[index])
        index += 1
    return found + args[index + 1:]


def option_value(args: list[str], short: str, *long: str) -> str | None:
    """What an option names in any of its forms: -B x, -Bx, -qB x, --create x, --create=x. None without the option."""
    for i, arg in enumerate(args):
        name, _, value = arg.partition("=") if arg.startswith("--") else ("", "", "")
        found = re.fullmatch(rf"-[a-zA-Z]*?[{short}](.*)", arg, re.DOTALL)
        if name in long or found:
            return (found[1] if found else value) or "".join(args[i + 1:i + 2])
    return None


def _options(words: list[str], valued: set[str]) -> int:
    """How many words from the first on are options of a wrapper, or the value of one."""
    index = 0
    while index < len(words) and words[index].startswith("-"):
        if words[index] == "--":
            return index + 1
        index += 2 if _takes_next(words[index], valued) else 1
    return index


def unwrap(tokens: list[str]) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """(what stands before the program: each shell keyword, and each wrapper with its options; the program and its
    arguments). The one place that says which program a command runs."""
    before: list[tuple[str, list[str]]] = []
    words = list(tokens)
    while words:
        name = command_name(words)
        if words[0] in _HEADERS:
            return before, []
        if words[0] == "function" or _ASSIGN_RE.match(words[0]):
            words = words[2 if words[0] == "function" else 1:]
        elif words[0] in KEYWORDS:
            before.append((words.pop(0), []))
        elif name not in WRAPPERS or name == "command" and words[1:2] in (["-v"], ["-V"]):  # it only says where a program is
            break
        else:
            count = 1 + _options(words[1:], WRAPPERS[name])
            before.append((name, words[1:count]))
            words = words[count + (WRAPPERS[name] is _TIMEOUT_VALUES):]  # less the duration of a timeout
            if name == "watch":
                words = ["eval", *words]  # it hands its words to a shell, as eval does
    return before, words


def loop(tokens: list[str]) -> tuple[str, list[str]] | None:
    """(the variable of a for, the words it goes through), else None."""
    head = [token for i, token in enumerate(tokens) if not KEYWORDS.issuperset(tokens[:i + 1])]
    return (head[1], head[3:]) if head[:1] == ["for"] and head[2:3] == ["in"] else None


def command_words(tokens: list[str]) -> list[str]:
    """The program a command runs and its arguments."""
    return unwrap(unredirected(tokens))[1]


def negated(tokens: list[str]) -> bool:
    """The shell takes the command's failure for success: behind ! and until."""
    return sum(name in ("!", "until") for name, _options in unwrap(tokens)[0]) % 2 == 1


def command_name(tokens: list[str]) -> str:
    return Path(tokens[0]).name if tokens else ""


def absolute(token: str, cwd: Path | None) -> Path | None:
    """Absolute path for a token, or None when it is relative and the cwd is unknown."""
    path = Path(token).expanduser()
    if path.is_absolute():
        return path
    return cwd / path if cwd is not None else None


SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}


def inner(tokens: list[str]) -> str | None:
    """The commands that `bash -c BODY` or `eval WORDS` holds, else None."""
    found = command_words(tokens)
    name, flagged = command_name(found), False
    if name == "eval":
        return " ".join(found[1:])
    for word in found[1:] if name in SHELLS else []:
        if word.startswith("-") and not word.startswith("--"):
            flagged = flagged or "c" in word[1:]
        elif flagged:
            return word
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

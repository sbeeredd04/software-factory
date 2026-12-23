"""Paths the agent must never change directly (ARCHITECTURE.md AD-7, AD-11).

Frozen examples belong to intake; run records, the intent log, its render and
installed.json belong to the kernel. A path is protected when it is one of these,
lies inside one, or is a directory that holds one inside .factory/ (so rm -rf of the
ticket or the runs folder counts). The guard checks file tools against
protected_block, and Bash commands through bash_block.
"""

from __future__ import annotations

import os
import re
from contextlib import suppress
from dataclasses import replace
from pathlib import Path

from factory_cli import example_files, runs, shell, tickets
from factory_cli.common import INSTALLED_FILE, STATE_DIR, Context, FactoryError, above, state_home, worktrees
from factory_cli.follow import Step

FROZEN_REASON = (
    "Examples for ticket {ticket} are frozen. To change one, append an intent entry "
    "(factory intent append) and re-run intake for the ticket; do not edit {path} directly."
)
KERNEL_REASON = "{path} is factory kernel state. Change it only through {way}; do not write, move or delete it directly."
# The command that owns each kernel path, longest prefix first; "" is .factory itself.
KERNEL_WAYS = (
    ("runs", "factory run"), ("intent", "factory intent append and factory intent render"),
    ("installed.json", "factory setup or factory repair"), ("features.json", "factory feature"),
    ("profile/recipe.toml", "factory profile prove"),
    ("profile/principle-checks.json", "factory principle prove"), ("profile/breaks", "factory principle prove"),
    ("audit", "factory audit save (drafts go in .factory/audit/drafts/)"),
    ("cache", "the kernel commands that use it, such as factory preflight"), ("queue", "factory queue"),
    ("autopilot", "factory autopilot mark"),
    ("authority.toml", "the director, by hand: it holds the director's grants"),
)
KERNEL_FILES = ("installed.json", "intent/log.jsonl", "intent/INTENT.md", "features.json", "profile/recipe.toml",
                "profile/principle-checks.json", "profile/breaks", "authority.toml")
KERNEL_DIRS = ("", "runs", "intent", "profile", "audit", "cache", "queue", "autopilot")  # "" is .factory itself
KERNEL_TREES = ("runs/", "audit/", "cache/", "queue/", "autopilot/")  # everything inside is kernel-written
DRAFTS = "audit/drafts/"  # inside audit/ but written by the skill, not the kernel
READ_ONLY = {
    "cat", "head", "tail", "grep", "egrep", "fgrep", "rg", "less", "more", "diff", "wc", "ls", "stat",
    "file", "sha256sum", "shasum", "md5sum", "echo", "printf", "test", "[", "[[", "jq", "mkdir", "factory",
    "pwd", "true", "realpath", "readlink", "basename", "dirname", "cut", "tr", "cmp", "du", "tree",
    "eval",  # what it holds is a command of its own (follow.py)
}
GIT_READS = {"add", "commit", "diff", "status", "log", "show", "blame", "ls-files", "grep", "rev-parse", "fetch"}
_INTERPRETERS = re.compile(rf"python[\d.]*|{'|'.join(shell.SHELLS)}|node|deno|bun|ruby|perl|php|source")
_INTERPRETER_VALUES = {"-W", "-X", "-o", "-r", "--require", "--import", "--loader"}
_COPY_VALUES = {"-S", "--suffix", "-m", "--mode", "-o", "--owner", "-g", "--group"}
_FIND_WRITES = ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls")
_AWK_OUT = re.compile(r'>>?\s*"([^"]+)"')  # print > "file" inside an awk program


def _ticket_frozen(ctx: Context, ticket: str) -> bool:
    try:
        lock = tickets.lock_path(ctx, ticket)
    except FactoryError:
        return False
    record = runs.load(ctx, ticket)
    if record is not None and record.get("phase") == "intake":
        return False  # intake re-drafts and freezes again
    return lock.exists()  # drafts stay writable in any phase until factory freeze writes the lock


def _frozen_tickets(ctx: Context, path: Path) -> list[str]:
    """Tickets whose frozen files path is, is inside, or contains (within tickets/).

    In a lane both the shared tickets folder and the lane's own copy count."""
    for root in (r.resolve(strict=False) for r in tickets.roots(ctx)):
        if path == root:
            return sorted(d.name for d in root.iterdir() if d.is_dir()) if root.is_dir() else []
        if path.parent == root:
            return [path.name]
    ticket = tickets.frozen_ticket_for(ctx, path)
    return [ticket] if ticket else []


def _kernel(ctx: Context, path: Path) -> bool:
    """Kernel state in the shared .factory/ or, in a lane, in the lane's own copy."""
    return _kernel_rel(ctx, path) is not None


def _way(rel: str) -> str:
    """The factory command that owns a kernel path, for the deny reason."""
    for prefix, way in KERNEL_WAYS:
        if rel == prefix or rel.startswith(f"{prefix}/"):
            return way
    return "factory commands"


def _kernel_rel(ctx: Context, path: Path) -> str | None:
    """The path relative to .factory when it is kernel state, else None."""
    for root in {ctx.state, ctx.local_state}:
        try:
            rel = path.relative_to(root.resolve(strict=False)).as_posix()
        except ValueError:
            continue
        rel = "" if rel == "." else rel
        if rel.startswith(DRAFTS):
            return None  # the audit skill writes its drafts here with a file tool
        if rel in KERNEL_DIRS or rel in KERNEL_FILES or rel.startswith((*KERNEL_TREES, *(f"{f}/" for f in KERNEL_FILES))):
            return rel
    return None


def _owner(ctx: Context, path: Path) -> Context:
    """The project whose .factory/ path lies in, when it is in this repository or in the one the session started in: a session
    can stand in one project and reach the state of another, or name it with --project."""
    states = [place for place in (path, *path.parents) if place.name == STATE_DIR and (place / INSTALLED_FILE).is_file()]
    if not states or states[0] in (ctx.state.resolve(), ctx.local_state.resolve()):
        return ctx
    project = states[0].parent
    began = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ctx.project).resolve()
    near = [above(place)[-1] for start in (ctx.project, began) for place, _branch in worktrees(start)]
    return replace(ctx, project=project, home=state_home(project)) if any(map(project.is_relative_to, near)) else ctx


def protected_block(ctx: Context, path: Path) -> str | None:
    """The deny reason when writing, moving or deleting path would change protected state."""
    resolved = path.resolve(strict=False)
    ctx = _owner(ctx, resolved)
    rel = _kernel_rel(ctx, resolved)
    if rel is not None:
        return KERNEL_REASON.format(path=path, way=_way(rel))
    for ticket in _frozen_tickets(ctx, resolved):
        if _ticket_frozen(ctx, ticket):
            return FROZEN_REASON.format(ticket=ticket, path=path)
    return None


def _redirects(tokens: list[str]) -> list[str]:
    return [tokens[i + 1] for i, tok in enumerate(tokens[:-1]) if ">" in tok and shell.is_operator(tok)]


def _operands(words: list[str]) -> list[str]:
    """Every argument, with the value of --opt=value forms as well."""
    found: list[str] = []
    for word in words:
        if "=" in word:
            found.append(word.split("=", 1)[1])  # --out=PATH and dd's of=PATH
        if not word.startswith("-"):
            found.append(word)
    return found


def _reports(args: list[str]) -> list[str]:
    """pytest runs the files it names; it writes only what an option names, as --junitxml=PATH."""
    return [arg.split("=", 1)[1] for arg in args if arg.startswith("-") and "=" in arg]


def _handed(args: list[str]) -> list[str]:
    """What an interpreter may write: every operand but the script it runs, or the tests of python -m pytest."""
    script = next(iter(shell.operands(args, _INTERPRETER_VALUES)), None)
    at = args.index(script) if script else len(args)
    if script in ("pytest", "unittest") and args[:at][-1:] == ["-m"]:
        return _reports(args)
    return _operands(args[:at] + args[at + 1:])


def _awk_writes(args: list[str]) -> list[str]:
    """awk writes with -i inplace, print > "file" and system(); a heuristic, not a parser."""
    if any(a.startswith("-i") for a in args):
        return _operands(args)
    found = [path for arg in args for path in _AWK_OUT.findall(arg)]
    if any("system" in arg or "|" in arg for arg in args):
        found += [word for arg in args for text in re.findall(r'"([^"]+)"', arg) for word in text.split()]
    return found


def touched(tokens: list[str]) -> list[str]:
    """Operands a segment may write, move or delete. Read-only commands touch none; sed only with -i; an interpreter not
    the script it runs; cp its last operand or that of -t; sort its -o file; uniq its second operand; awk what its
    program redirects to. Every operand of anything else counts, so mv and rsync --remove-source-files do."""
    words = shell.command_words(tokens)
    name = shell.command_name(words)
    args = words[1:]
    if name == "git":
        parsed = shell.git_args(words, None)
        return [] if parsed is None or parsed[0] in GIT_READS else _operands(parsed[1])
    if name in ("pytest", "py.test"):
        return _reports(args)
    if name in READ_ONLY or (name == "find" and not any(a in _FIND_WRITES for a in args)):
        return []
    if name == "sed" and shell.option_value(args, "i", "--in-place") is None:
        return []
    if _INTERPRETERS.fullmatch(name) or words[:1] == ["."]:
        return _handed(args)
    if name in ("cp", "install"):
        into = shell.option_value(args, "t", "--target-directory")
        return [into] if into else shell.operands(args, _COPY_VALUES)[-1:]
    if name == "sort":
        return [out] if (out := shell.option_value(args, "o", "--output")) else []
    if name == "uniq":
        return [a for a in args if not a.startswith("-")][1:2]
    if name in ("awk", "gawk", "mawk", "nawk"):
        return _awk_writes(args)
    return _operands(args)


def _own_run(path: Path, tokens: list[str]) -> bool:
    """The command is what the example's run line names, which freeze and verify run: it writes nothing there."""
    line = None
    with suppress(OSError):
        if path.resolve(strict=False).parent.name == tickets.EXAMPLES and path.is_file():
            line = example_files.directive("".join((example_files.lines(path, tickets.NO_REJECT) or [])[:1]), "run")
    return shell.command_words(tokens) in map(shell.command_words, shell.segments(line or ""))


def _path_for(token: str, cwd: Path | None) -> Path | None:
    text = shell.expand(token, cwd)
    if not shell.resolvable(text):
        return None
    directory, globbed = shell.glob_prefix(text)
    return shell.absolute(directory if globbed else text, cwd)


def bash_block(ctx: Context, steps: list[Step]) -> str | None:
    """The deny reason when any segment would change a protected path."""
    for tokens, cwd, _worlds in steps:
        parsed = shell.git_args(tokens, cwd)
        base = parsed[2] if parsed is not None else cwd
        pairs = [*((t, cwd, True) for t in _redirects(tokens)), *((t, base, False) for t in touched(tokens))]
        for token, where, redirected in pairs:
            path = _path_for(token, where)
            reason = protected_block(ctx, path) if path is not None else None
            if reason and (redirected or not _own_run(path, tokens)):
                return reason
    return None

"""What `factory freeze` finds out before it locks a ticket's examples (AD-7, pending director sign-off).

A frozen example cannot be edited. One that cannot run, or that passes before the change exists, therefore fails every verify to
come: the run parks, or the agent closes the ticket and starts another. So freeze first runs each example once the way verify
will, on the code without the change, and locks nothing while one of them could never pass. It also says how the others fail
today: that should be the missing behaviour, not a slip in the example.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from collections.abc import Callable
from contextlib import nullcontext, suppress
from pathlib import Path

from factory_cli import binding, example_files, fair_base, follow, lanes, leftovers, runs, shell, tickets, unmerged
from factory_cli.common import Context, FactoryError, git_names, read_json, shown
from factory_cli.verify_examples import EXAMPLE_TIMEOUT, _Base, example_command, run_example, state_rel
from factory_cli.verify_shell import clip

_NO_TEST = 5  # what pytest exits with when it collects none
_PYTHON = re.compile(r"python[\d.]*")
_PYTHON_READS = ["-c", "import ast, sys; ast.parse(open(sys.argv[1], 'rb').read(), sys.argv[1])"]
_READS = {**dict.fromkeys(shell.SHELLS, ["-n"]), "ruby": ["-c"], "node": ["--check"]}  # how a program reads a file without running it


def _torn(command: str) -> str:
    """What the shell says about a command it cannot even read, else nothing."""
    read = subprocess.run(["/bin/sh", "-n", "-c", command], capture_output=True, text=True, errors="replace")
    return clip(read.stderr) if read.returncode else ""


def _steps(command: str, project: Path) -> list[tuple[list[str], Path]]:
    """The words of each command on the run line, with the folder it runs in."""
    return [([word for word in shell.unwrap(tokens)[1] if not shell.is_operator(word)], cwd)
            for tokens, cwd, _worlds in follow.follow(command, project) if cwd]


def _reader(words: list[str], handed: Callable[[str], bool], suffix: str, placed: bool) -> list[str]:
    """The program of this command, told to read the example without running it. Empty for a program that cannot, for one that
    is handed another file first, and for an option with a value, such as a loader that lets node read more than its own."""
    name, rest = shell.command_name(words), words[1:]
    python = bool(_PYTHON.fullmatch(name))
    if name in ("pytest", "py.test") or (python and rest[:2] == ["-m", "pytest"]):
        return [words[0] if python else "python3", *_PYTHON_READS] if suffix == ".py" and (placed or any(map(handed, rest))) else []
    if name == "go":
        return ["gofmt", "-e", "-l"] if suffix == ".go" and (placed or any(map(handed, rest))) else []
    first = next((i for i, word in enumerate(rest) if not word.startswith("-")), len(rest))
    if not any(map(handed, rest[first:first + 1])) or any("=" in option for option in rest[:first]):
        return []
    if name == "node" and suffix not in (".js", ".mjs", ".cjs"):
        return []
    return [words[0], *_PYTHON_READS] if python else [words[0], *_READS[name]] if name in _READS else []


def _unparsed(ctx: Context, path: Path, command: str) -> str:
    """What the program that the run line hands the example to says when it only reads it. Nothing when it parses, or when no
    such program is there: the words "syntax error" in a run's output also come from a name the change will export, or from
    JSON it will print."""
    place = example_files.place(path, tickets.NO_REJECT)
    known = {ctx.project / name for name in (state_rel(ctx, path), place) if name}
    for words, cwd in _steps(command, ctx.project):
        reader = _reader(words, lambda word, cwd=cwd: _at(cwd, word) in known, path.suffix, bool(place))
        try:
            read = subprocess.run([*reader, str(path)], cwd=cwd, capture_output=True, text=True, errors="replace") if reader else None
        except OSError:
            continue
        if read and read.returncode:
            return clip(read.stderr) or f"exit {read.returncode}"
    return ""


def _at(cwd: Path, word: str) -> Path:
    return Path(os.path.normpath(cwd / word.split("::")[0]))


def _slip(ctx: Context, path: Path, command: str) -> str:
    """A path under .factory/ on the run line that is not there. The change is what lies outside .factory/, so nothing will add
    it. Only a spike writes there, its decision, and never into the examples."""
    spike = tickets.meta(ctx, path.relative_to(tickets.tickets_root(ctx)).parts[0])["kind"] == "spike"
    for words, cwd in _steps(command, ctx.project):
        for word in words:
            named = _at(cwd, word)
            fixed = shell.resolvable(word) and not any(mark in word for mark in shell.GLOB_CHARS)
            if fixed and ctx.local_state in named.parents and not named.exists() and not (spike and tickets.EXAMPLES not in named.parts):
                return shown(ctx, named)
    return ""


def _hidden_unittest(ctx: Context, path: Path, command: str, output: str) -> bool:
    """unittest turns a .factory/... argument into a dotted name with an empty first component."""
    if not output.rstrip().endswith("ValueError: Empty module name"):
        return False
    local = ctx.project / state_rel(ctx, path)
    for words, cwd in _steps(command, ctx.project):
        if not _PYTHON.fullmatch(shell.command_name(words)) or "-m" not in words:
            continue
        index = words.index("-m")
        if any(not flag.startswith("-") or flag in ("--", "-c", "-") for flag in words[1:index]):
            continue
        if words[index + 1:index + 2] == ["unittest"] and any(
            word.startswith((".factory/", "./.factory/")) and _at(cwd, word) == local for word in words[index + 2:]
        ):
            return True
    return False


def _to_come(ctx: Context, output: str, place: str | None) -> bool:
    """Whether what could not be started is a path inside the project that is not there yet, so the change can add it. The
    shell, or a script it runs, names it on the last line that is theirs, since a trap may print after it. A bare name that
    was looked up on PATH is none, and neither is a path under .factory/."""
    project, starters = ctx.project, {*shell.SHELLS, *shell.WRAPPERS}
    said = [rest for who, _, rest in (line.partition(":") for line in output.splitlines())
            if Path(who).name in starters or who == place or (project / who).is_file()]
    last = said[-1] if said else ""
    for word in re.split(r"[\s:'\"`]+", last):
        path = (project / word).resolve()
        named = "/" in word or (Path(word).suffix and "not found" not in last)
        if named and project.resolve() in path.parents and ctx.local_state.resolve() not in path.parents and not path.exists():
            ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", str(project / word)], capture_output=True)
            return ignored.returncode != 0  # an ignored path is installed or built, not written by the change
    return False


def _unusable(ctx: Context, path: Path, keeps: bool, env: dict[str, str]) -> tuple[str, str]:
    """(why verify could never pass this example, how it fails today); one of the two is empty."""
    command, place = example_command(ctx, path), example_files.place(path, tickets.NO_REJECT)
    if command is None:
        return "names no command: its first line is not `# run: <command>` and it is not .py, .sh or executable", ""
    torn = _torn(command)
    if torn:
        return f"is no shell command on its run line, `{clip(command)}`: {torn}", ""
    wrong = place and example_files.bad_place(place, (ctx.project,))
    if wrong:
        return f"cannot be placed: {wrong}", ""
    seen = run_example(path, command, ctx.project, EXAMPLE_TIMEOUT, env)
    if seen["result"] == "error":
        return f"does not end: {seen['detail']}", ""
    if seen["code"] == 0:
        return ("", "") if keeps else ("passes without the change, so it shows nothing about it", "")
    slip = _slip(ctx, path, command)
    if slip:
        return f"names {slip} on its run line, which is not there; the change adds nothing under .factory/", ""
    if seen["code"] in (126, 127) and not _to_come(ctx, seen.get("output", ""), place):
        return f"cannot run here: {seen['detail']}", ""
    if seen["code"] == _NO_TEST and "pytest" in command:
        return "holds no test that pytest finds", ""
    if _hidden_unittest(ctx, path, command, seen.get("output", "")):
        return ("cannot be imported by unittest under .factory/. Use `# run: python3 -m unittest test_example.py` "
                "and `# at: test_example.py` on line two, choosing an unused module name", "")
    broken = _unparsed(ctx, path, command)
    if broken:
        return f"does not parse: {broken}", ""
    return "", f"exit {seen['code']}: {seen['detail']}"


def _start(ctx: Context, ticket: str) -> str | None:
    """The commit the change starts from: the run's own, else HEAD. None when git has no such commit: the tree as it is."""
    record = runs.load(ctx, ticket) or {}
    named = unmerged.own_start(ctx, record) if record.get("base_sha") else "HEAD"
    found = subprocess.run(["git", "-C", str(ctx.project), "rev-parse", "--verify", "-q", f"{named}^{{commit}}"], capture_output=True, text=True)
    return found.stdout.strip() or None


def _bytes(base: Path) -> dict[str, bytes]:
    return {name: (base / name).read_bytes() for name in tickets.hash_examples(base)}


def _put_back(base: Path, kept: dict[str, bytes]) -> list[str]:
    """The files under examples/ that a trial run added or changed, and each as it was: left there, an output file is
    locked with the examples at the next freeze, and the first verify finds it changed."""
    now = _bytes(base)
    wrote = sorted(name for name in {*kept, *now} if kept.get(name) != now.get(name))
    for name in wrote:
        (base / name).write_bytes(kept[name]) if name in kept else (base / name).unlink()
    return wrote


def fails_today(ctx: Context, ticket: str) -> dict[str, str]:
    """How each example fails on the code without the change. Refuses when one could never pass verify."""
    base, start = tickets.ticket_dir(ctx, ticket), _start(ctx, ticket)
    keeps = tickets.meta(ctx, ticket)["kind"] == "refactor"  # its examples hold before and after
    cases, kept, seen = tickets.cases(ctx, ticket), _bytes(base), {}
    fair_base.recover(ctx)  # before the paths of the change are listed: a killed base run hides them
    before = _Base(ctx, ticket, start).window() if start else nullcontext()
    with leftovers.quietly(ctx), lanes.mirrored(ctx, [ticket]), before:  # a trial run writes as any test run does
        for path in cases:
            why, today = _unusable(ctx, path, keeps, fair_base.base_env(ctx))
            wrote = _put_back(base, kept)
            seen[path] = (f"writes {', '.join(wrote)} into the examples, so its next run would break the lock; "
                          "a temporary folder is the place", "") if wrote and not why else (why, today)
    wrong = [f"{path.name} {why}" for path, (why, _today) in seen.items() if why]
    if wrong:
        recovery = "Correct it and freeze again"
        if tickets._pending(runs.load(ctx, ticket) or {}):
            recovery = "Keep the submitted files. If they need correction, park this ticket and start fresh authorized intake."
        raise FactoryError("unusable_example", "nothing is frozen, because a frozen example cannot be edited and verify would never pass: "
                           + "; ".join(wrong) + ". " + recovery)
    return {path.relative_to(base).as_posix(): today for path, (_why, today) in seen.items() if today}


def _committed(ctx: Context, record: dict) -> list[str]:
    """The files outside .factory/ that the run's own commits change, whatever branch is checked out."""
    branch = f"refs/heads/{record.get('branch')}"
    span = f"{unmerged.own_start(ctx, record, branch)}..{branch}"
    with suppress(FactoryError):  # no such branch: no commit
        return sorted(set(git_names(ctx.project, "log", "--format=", "--name-only", "-z", span, "--", ".", ":(exclude).factory")))
    return []


def _undo(ctx: Context, ticket: str) -> dict:
    """Take the lock off while the run has changed no code: there is nothing yet that an example could be bent to fit.
    The run is asked, not the checkout: another branch or a stash hides the code, and a file nobody committed is no change."""
    with runs._open_record(ctx, ticket) if runs.load(ctx, ticket) else nullcontext() as record:
        return _remove_lock(ctx, ticket, record)


def _remove_lock(ctx: Context, ticket: str, record: dict | None) -> dict:
    lock = tickets.lock_path(ctx, ticket)
    if not lock.is_file():
        raise FactoryError("no_lock", f"ticket {ticket} is not frozen, so its examples can be edited")
    written = _committed(ctx, record) if record else []
    if written:
        raise FactoryError("already_frozen", f"the run has changed the code ({', '.join(written[:3])}), and the examples are what judges it")
    judged = record and any(event.get("event") == "verdict" for event in record.get("history") or [])
    if record and (judged or runs.answered_since_raise(record) or record.get("phase") not in ("ground", "intake", "plan", "build")):
        raise FactoryError("already_frozen", f"the examples of {ticket} stay as they were approved or verified")
    if record:
        tickets.require_lock(ctx, record)
        runs._event(record, binding.UNFROZEN, {"files": read_json(lock).get("files"), "lock": None})
        runs._save(ctx, record)
    lock.unlink()
    return {"ticket": ticket, "frozen": False}


def _baseline(ctx: Context, ticket: str, *, drafting: bool = False) -> str:
    """Check the current worktree, index and tip, without hiding any change for the base replay."""
    record = runs.load(ctx, ticket) or {}
    if not record.get("base_sha") or not record.get("branch") or unmerged.checked_out(ctx) != record["branch"]:
        raise FactoryError("baseline_changed", "an early freeze needs a run with its starting commit and its own branch checked out")
    start = _start(ctx, ticket)
    if not start or start != record["base_sha"]:
        raise FactoryError("baseline_changed", "the original starting commit is unavailable or the run has taken in changes")
    paths = set(fair_base.changed_paths(ctx.project, start))
    for revisions in (("--cached", start), (start, "HEAD")):
        paths.update(git_names(ctx.project, "diff", "--name-only", "-z", "--no-renames", *revisions, "--", ".", ":(exclude).factory"))
    if paths:
        advice = tickets.draft_recovery(record) if drafting else tickets.FREEZE_PUBLISHED
        changed = ", ".join(sorted(paths)[:3])
        raise FactoryError("baseline_changed", f"Work outside .factory differs from the start ({changed}). "
                           f"Keep existing edits. {advice}")
    return start


def _cmd_freeze(args: argparse.Namespace, ctx: Context) -> dict:
    if args.undo:
        return _undo(ctx, args.ticket)
    draft = tickets.freezable(ctx, args.ticket)
    if args.before_build:
        fair_base.recover(ctx)
        start = _baseline(ctx, args.ticket)
    today = fails_today(ctx, args.ticket)
    if args.before_build:
        if _baseline(ctx, args.ticket) != start or tickets.freezable(ctx, args.ticket) != draft:
            raise FactoryError("baseline_changed", "the starting point or examples changed during the check")
        locked = tickets.freeze(ctx, args.ticket, today, baseline=start)
        return {**locked, "fails_today": today, "baseline": {"base_sha": start, "lock": tickets.lock_id(ctx, args.ticket)}}
    return {**tickets.freeze(ctx, args.ticket, today), "fails_today": today}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `freeze ID [--undo | --before-build]`."""
    parser = sub.add_parser("freeze", help="run a ticket's examples once on the code without the change, then hash them into examples.lock")
    parser.add_argument("ticket")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--undo", action="store_true", help="take the lock off to correct an example; only until the run changes any code")
    mode.add_argument("--before-build", action="store_true", help="record the starting commit and lock only on an unchanged project")
    parser.set_defaults(func=_cmd_freeze)

"""What `factory freeze` finds out before it locks a ticket's examples (AD-7, pending director sign-off).

A frozen example cannot be edited. One that cannot run, or that passes before the change exists, therefore fails every verify to
come: the run parks, or the agent closes the ticket and starts another. So freeze first runs each example once the way verify
will, on the code without the change, and locks nothing while one of them could never pass. It also says how the others fail
today: that should be the missing behaviour, not a slip in the example.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path

from factory_cli import example_files, fair_base, lanes, leftovers, runs, tickets, unmerged
from factory_cli.common import Context, FactoryError, read_json
from factory_cli.verify_examples import EXAMPLE_TIMEOUT, _Base, example_command, run_example
from factory_cli.verify_shell import clip

_NO_TEST = 5  # what pytest exits with when it collects none
_PYTHON = ["python3", "-c", "import ast, sys; ast.parse(open(sys.argv[1], 'rb').read(), sys.argv[1])"]
_PARSERS = {".py": _PYTHON, ".sh": ["sh", "-n"], ".bash": ["bash", "-n"], ".rb": ["ruby", "-c"], ".go": ["gofmt", "-e", "-l"],
            ".js": ["node", "--check"], ".mjs": ["node", "--check"], ".cjs": ["node", "--check"]}


def _torn(command: str) -> str:
    """What the shell says about a command it cannot even read, else nothing."""
    read = subprocess.run(["/bin/sh", "-n", "-c", command], capture_output=True, text=True, errors="replace")
    return clip(read.stderr) if read.returncode else ""


def _unparsed(path: Path) -> str:
    """What the language's own parser says against the example file. Nothing when it parses, or when no parser for it is
    here: the words "syntax error" in a run's output also come from a name the change will export, or from JSON it will
    print."""
    parser = _PARSERS.get(path.suffix)
    try:
        read = subprocess.run([*parser, str(path)], capture_output=True, text=True, errors="replace") if parser else None
    except OSError:
        return ""
    return clip(read.stderr) or f"exit {read.returncode}" if read and read.returncode else ""


def _to_come(project: Path, output: str) -> bool:
    """Whether what could not be started is a path inside the project that is not there yet, so the change can add it.
    The shell names it on its last line; a bare name that was looked up on PATH is none."""
    last = (output.strip().splitlines() or [""])[-1]
    for word in re.split(r"[\s:'\"`]+", last):
        path = project / word
        named = "/" in word or (Path(word).suffix and "not found" not in last)
        if named and project.resolve() in path.resolve().parents and not path.exists():
            ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", str(path)], capture_output=True)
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
    if seen["code"] in (126, 127) and not _to_come(ctx.project, seen.get("output", "")):
        return f"cannot run here: {seen['detail']}", ""
    if seen["code"] == _NO_TEST and "pytest" in command:
        return "holds no test that pytest finds", ""
    broken = _unparsed(path)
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
    left: list[dict] = []
    with leftovers.watched(ctx, left), lanes.mirrored(ctx, [ticket]), before:  # a trial run writes as any test run does
        for path in cases:
            why, today = _unusable(ctx, path, keeps, fair_base.base_env(ctx))
            wrote = _put_back(base, kept)
            seen[path] = (f"writes {', '.join(wrote)} into the examples, so its next run would break the lock; "
                          "a temporary folder is the place", "") if wrote and not why else (why, today)
    wrong = [f"{path.name} {why}" for path, (why, _today) in seen.items() if why]
    unsure = [found["detail"] for found in left if found["result"] != "skipped"]
    if unsure:
        raise FactoryError("tree_changed", "nothing is frozen, because the trial run did not see the tree it should: " + "; ".join(unsure))
    sys.stderr.writelines(f"factory: {found['detail']}\n" for found in left)
    if wrong:
        raise FactoryError("unusable_example", "nothing is frozen, because a frozen example cannot be edited and verify would never pass: "
                           + "; ".join(wrong) + ". Correct it and freeze again")
    return {path.relative_to(base).as_posix(): today for path, (_why, today) in seen.items() if today}


def _committed(ctx: Context, record: dict) -> list[str]:
    """The files outside .factory/ that the run's own commits change, whatever branch is checked out."""
    branch = f"refs/heads/{record.get('branch')}"
    span = f"{unmerged.own_start(ctx, record, branch)}..{branch}"
    found = subprocess.run(["git", "-C", str(ctx.project), "log", "--format=", "--name-only", span, "--", ".", ":(exclude).factory"],
                           capture_output=True, text=True, errors="surrogateescape")
    return sorted(set(found.stdout.split("\n")) - {""}) if found.returncode == 0 else []  # no such branch: no commit


def _undo(ctx: Context, ticket: str) -> dict:
    """Take the lock off while the run has changed no code: there is nothing yet that an example could be bent to fit.
    The run is asked, not the checkout: another branch or a stash hides the code, and a file nobody committed is no change."""
    lock, record = tickets.lock_path(ctx, ticket), runs.load(ctx, ticket)
    if not lock.is_file():
        raise FactoryError("no_lock", f"ticket {ticket} is not frozen, so its examples can be edited")
    written = _committed(ctx, record) if record else []
    if written:
        raise FactoryError("already_frozen", f"the run has changed the code ({', '.join(written[:3])}), and the examples are what judges it")
    judged = record and any(event.get("event") == "verdict" for event in record.get("history") or [])
    if record and (judged or runs.approved(record) or record.get("phase") not in ("ground", "intake", "plan", "build")):
        raise FactoryError("already_frozen", f"the examples of {ticket} stay as they were approved or verified")
    if record:
        runs.note(ctx, ticket, "unfrozen", {"files": read_json(lock).get("files")})
    lock.unlink()
    return {"ticket": ticket, "frozen": False}


def _cmd_freeze(args: argparse.Namespace, ctx: Context) -> dict:
    if args.undo:
        return _undo(ctx, args.ticket)
    tickets.freezable(ctx, args.ticket)
    today = fails_today(ctx, args.ticket)
    return {**tickets.freeze(ctx, args.ticket, today), "fails_today": today}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `freeze ID [--undo]`."""
    parser = sub.add_parser("freeze", help="run a ticket's examples once on the code without the change, then hash them into examples.lock")
    parser.add_argument("ticket")
    parser.add_argument("--undo", action="store_true", help="take the lock off to correct an example; only until the run changes any code")
    parser.set_defaults(func=_cmd_freeze)

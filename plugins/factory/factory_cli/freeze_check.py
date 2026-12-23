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
from contextlib import nullcontext
from pathlib import Path

from factory_cli import example_files, fair_base, lanes, runs, tickets
from factory_cli.common import Context, FactoryError
from factory_cli.verify_examples import EXAMPLE_TIMEOUT, _Base, _is_example, example_command, run_example
from factory_cli.verify_shell import clip

_NO_TEST = 5  # what pytest exits with when it collects none
_NO_SYNTAX = re.compile(r"syntax ?error|IndentationError|TabError", re.IGNORECASE)
_PLACE = re.compile(r"([^\s\"'():]+\.\w+)(?:\", line |: line |: ?)\d+")  # name.js:2, "name.py", line 2, name.sh: line 2


def _torn(command: str) -> str:
    """What the shell says about a command it cannot even read, else nothing."""
    read = subprocess.run(["/bin/sh", "-n", "-c", command], capture_output=True, text=True, errors="replace")
    return clip(read.stderr) if read.returncode else ""


def _unparsed(path: Path, place: str | None, output: str) -> bool:
    """Whether the run ended on a syntax error in the example itself, not in the code it loads."""
    error = _NO_SYNTAX.search(output)
    named = _PLACE.findall(output[:error.end()]) if error else []
    return bool(named) and Path(named[-1]).name in (path.name, Path(place or path).name)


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
    if seen["code"] in (126, 127):
        return f"cannot run here: {seen['detail']}", ""
    if seen["code"] == _NO_TEST and "pytest" in command:
        return "holds no test that pytest finds", ""
    if _unparsed(path, place, seen.get("output", "")):
        return f"does not parse: {seen['detail']}", ""
    return "", f"exit {seen['code']}: {seen['detail']}"


def _start(ctx: Context, ticket: str) -> str | None:
    """The commit the change starts from: the run's own, else HEAD. None when git has no such commit: the tree as it is."""
    named = (runs.load(ctx, ticket) or {}).get("base_sha") or "HEAD"
    found = subprocess.run(["git", "-C", str(ctx.project), "rev-parse", "--verify", "-q", f"{named}^{{commit}}"], capture_output=True, text=True)
    return found.stdout.strip() or None


def fails_today(ctx: Context, ticket: str) -> dict[str, str]:
    """How each example fails on the code without the change. Refuses when one could never pass verify."""
    base, start = tickets.ticket_dir(ctx, ticket), _start(ctx, ticket)
    keeps = tickets.meta(ctx, ticket)["kind"] == "refactor"  # its examples hold before and after
    cases = [base / name for name in tickets.hash_examples(base) if _is_example(base / name)]
    before = _Base(ctx, ticket, start).window() if start else nullcontext()
    with lanes.mirrored(ctx, [ticket]), before:
        seen = {path: _unusable(ctx, path, keeps, fair_base.base_env(ctx)) for path in cases}
    wrong = [f"{path.name} {why}" for path, (why, _today) in seen.items() if why]
    if wrong:
        raise FactoryError("unusable_example", "nothing is frozen, because a frozen example cannot be edited and verify would never pass: "
                           + "; ".join(wrong) + ". Correct it and freeze again")
    return {path.relative_to(base).as_posix(): today for path, (_why, today) in seen.items() if today}


def _undo(ctx: Context, ticket: str) -> dict:
    """Take the lock off while the run has changed no code: there is nothing yet that an example could be bent to fit."""
    lock, record = tickets.lock_path(ctx, ticket), runs.load(ctx, ticket)
    if not lock.is_file():
        raise FactoryError("no_lock", f"ticket {ticket} is not frozen, so its examples can be edited")
    start = _start(ctx, ticket) if record else None
    written = fair_base.changed_paths(ctx.project, start) if start else []
    if written:
        raise FactoryError("already_frozen", f"the run has changed the code ({', '.join(written[:3])}), and the examples are what judges it")
    if record and (runs.approved(record) or record.get("phase") not in ("ground", "intake", "plan", "build")):
        raise FactoryError("already_frozen", f"the examples of {ticket} stay as they were approved or verified")
    lock.unlink()
    return {"ticket": ticket, "frozen": False}


def _cmd_freeze(args: argparse.Namespace, ctx: Context) -> dict:
    if args.undo:
        return _undo(ctx, args.ticket)
    tickets.freezable(ctx, args.ticket)
    today = fails_today(ctx, args.ticket)
    return {**tickets.freeze(ctx, args.ticket), "fails_today": today}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `freeze ID [--undo]`."""
    parser = sub.add_parser("freeze", help="run a ticket's examples once on the code without the change, then hash them into examples.lock")
    parser.add_argument("ticket")
    parser.add_argument("--undo", action="store_true", help="take the lock off to correct an example; only until the run changes any code")
    parser.set_defaults(func=_cmd_freeze)

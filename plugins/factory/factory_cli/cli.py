"""Thin dispatcher. Each area module exposes register(subparsers); handlers take
(args, ctx) and return a dict printed as one JSON object (ARCHITECTURE.md AD-4).

Only common is imported at module level, so an old Python still gets a JSON
python_version answer instead of an ImportError (the areas need 3.11 for tomllib).
"""

from __future__ import annotations

import argparse
import errno
import importlib
import os
import sys

from factory_cli.common import (
    MIN_PYTHON, Context, FactoryError, dumps, is_text, plugin_root, python_version, resolve_project, state_home,
)

# Top-level commands in help order. Only these modules may be selected by argv.
COMMAND_AREAS = {
    "status": "project", "config": "config",
    "setup": "setup", "doctor": "setup", "repair": "setup", "uninstall": "setup",
    "module": "modules", "intent": "intent", "ticket": "tickets", "verify-lock": "tickets",
    "freeze": "freeze_check", "run": "runs", "next": "next", "tier": "tier",
    "guard": "guard", "context-size": "context", "begin": "begin", "verify": "verify_run",
    "regress": "regress", "seal": "seal", "land": "land", "stop": "stop", "fuel": "fuel",
    "checkpoint": "resume", "remote": "remote", "pr": "pr_tend", "feature": "features",
    "help": "diagnose", "diagnose": "diagnose", "readiness": "readiness", "profile": "profile", "audit": "audit", "principle": "principle_checks",
    "finding": "findings", "review": "review", "ask": "ask", "authority": "authority",
    "queue": "queue", "preflight": "preflight", "assume": "assume", "assumed": "assume",
    "strike": "strike", "retire": "retire", "autopilot": "autopilot", "improve": "improve",
    "focus": "focus", "distinguish": "distinguish", "assignment": "assignment",
    "progress": "progress", "recovery": "recovery",
}
AREA_NAMES = tuple(dict.fromkeys(COMMAND_AREAS.values()))


def _areas(argv: list[str]) -> tuple[str, ...]:
    """Narrow registration for a plain command, optionally after --project DIR or --project=DIR.
    Root help, unknown commands and unusual prefixes need the complete parser. Argparse always
    parses the original argument list, including the project option.
    """
    if len(argv) >= 2 and argv[0] == "--project" and not argv[1].startswith("-"):
        argv = argv[2:]
    elif argv and argv[0].startswith("--project="):
        argv = argv[1:]
    if argv and argv[0] in COMMAND_AREAS:
        return (COMMAND_AREAS[argv[0]],)
    return AREA_NAMES


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # usage errors exit 2 with JSON
        sys.stdout.write(dumps({"error": {"code": "usage", "message": message}}))
        raise SystemExit(2)


def build_parser(areas: tuple[str, ...] = AREA_NAMES, *, prog: str = "factory") -> argparse.ArgumentParser:
    title = "sstack" if prog == "sstack" else "Software Factory"
    parser = _Parser(prog=prog, description=f"{title} kernel CLI")
    parser.add_argument("--project", help="project root (default: the set-up project the current folder lies in, else the git top level)")
    sub = parser.add_subparsers(dest="command", parser_class=_Parser)
    for name in areas:
        importlib.import_module(f"factory_cli.{name}").register(sub)
    _accept_session(parser)
    return parser


def _accept_session(parser: argparse.ArgumentParser) -> None:
    """Give every leaf command a --session it ignores when it has none of its own: agents pass their
    session id to every factory call, and an unrecognized argument would refuse a command that needs none."""
    nested = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    for action in nested:
        for child in dict.fromkeys(action.choices.values()):
            _accept_session(child)
    if not nested and "--session" not in parser._option_string_actions:
        parser.add_argument("--session", dest="ignored_session", help=argparse.SUPPRESS)


def _command(argv: list[str]) -> str | None:
    """The first positional word, skipping --project and its value."""
    skip = False
    for word in argv:
        if skip:
            skip = False
        elif word == "--project":
            skip = True
        elif not word.startswith("-"):
            return word
    return None


def python_gate(argv: list[str], *, prog: str = "factory") -> tuple[int, dict | None] | None:
    """(exit code, JSON or None) when Python is older than MIN_PYTHON, else None.

    doctor reports a python_version fault; status says so in its line; guard stays
    silent, as it does on any fault; every other command is refused.
    """
    major, minor = python_version()
    if (major, minor) >= MIN_PYTHON:
        return None
    need = ".".join(str(part) for part in MIN_PYTHON)
    message = f"Python {major}.{minor} is older than {need}; run the {prog} CLI with python3 {need} or later"
    command = _command(argv)
    if command == "doctor":
        fault = {"code": "python_version", "path": sys.executable, "message": message, "repair": False}
        return 0, {"healthy": False, "faults": [fault], "recommendations": []}
    if command == "status":
        line = f"{'Factory' if prog == 'factory' else prog}: {message}."
        if "--hook" in argv:
            return 0, {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}
        return 0, {"line": line}
    if command == "guard":
        sys.stderr.write(f"{prog} guard: {message}; staying silent\n")
        return 0, None
    return 1, {"error": {"code": "python_version", "message": message}}


def main(argv: list[str], *, prog: str = "factory") -> int:
    gated = python_gate(argv, prog=prog)
    if gated is not None:
        if gated[1] is not None:
            sys.stdout.write(dumps(gated[1]))
        return gated[0]
    place = next((place for place, word in enumerate(argv, 1) if not is_text(word)), None)
    if place is not None:  # before any command runs, so nothing is half written
        sys.stdout.write(dumps({"error": {"code": "invalid_text", "message": f"argument {place} must be UTF-8 text"}}))
        return 1
    parser = build_parser(_areas(argv), prog=prog)
    args = parser.parse_args(argv)
    handler = getattr(args, "func", None)
    if handler is None:
        parser.error("a command is required")
    try:
        if args.command == "readiness" and any(key in os.environ for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")):
            raise FactoryError("project_scope", "Check readiness in the target checkout without Git path overrides.")
        project = resolve_project(args.project, session_fallback=args.command != "readiness")
        ctx = Context(project=project, plugin_root=plugin_root(), home=state_home(project), prog=prog)
        result = handler(args, ctx)
        answer = "" if result is None else dumps(result)
    except FactoryError as exc:
        sys.stdout.write(dumps({"error": {"code": exc.code, "message": exc.message}}))
        return 1
    except Exception as exc:  # never a traceback (AD-4)
        code = "disk_full" if isinstance(exc, OSError) and exc.errno == errno.ENOSPC else "internal"
        sys.stdout.write(dumps({"error": {"code": code, "message": f"{type(exc).__name__}: {exc}"}}))
        return 1
    sys.stdout.write(answer)
    return 0

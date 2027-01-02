"""Project-level reads: installed.json and the SessionStart status line (ARCHITECTURE.md AD-5, AD-12).

`status` must never fail hard: any error yields a "not set up" line. `status --hook`
wraps the line in the SessionStart hookSpecificOutput shape. Unattended mode is on when
FACTORY_UNATTENDED=1 or the session is marked by the autopilot launcher (autopilot.py).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import select
import shlex
import sys
from pathlib import Path

from factory_cli import autopilot, claims, config
from factory_cli.common import INSTALLED_FILE, STATE_DIR, Context, FactoryError, git_names, read_json

TERMINAL_PHASES = frozenset({"done", "closed"})
PHASE_ORDER = ("ground", "intake", "plan", "build", "verify", "integrate", "report", "parked")
# In a session with a person, ticket or not. H55: 22 of 24 vague asks got this list before the first edit, 5 of 24 without it;
# of 20 asks with nothing open one did.
SAY_BACK = ("Before the first edit for a request, list the choices it leaves open that the user would notice and your pick for "
            "each, numbered, and wait: the user strikes what is wrong. No such choice: build at once. Told to go on alone: "
            "build, and end with that list.")
# Behind it, once the record holds anything to decide from. H97: 36 of 36 sessions without a command had the second agent read the list
# first, 0 of 36 without this sentence, and of 70 wishes nobody had said the list then had 45 as the person wants them against 31.
SECOND_LOOK = ("Before you show that list or build on it, give it and the request, with `(guess)` behind every pick, to one "
               "fresh factory:stand-in agent: what it says of a pick is your pick.")
# H98: without it 57 of the 91 entries that 24 sessions wrote were the agent's own picks, with it 0 of 31, and all 31 things the person had
# settled stood there. Later sessions obey what stands on the record, so a guess nobody objected to would become a rule.
RULINGS = ("On the record (`factory intent append`) goes, before you build, what the user settles beyond the request itself: by striking a line, "
           "by an answer or in passing. Keep plan approval on its run. A pick they only let stand is not theirs and stays off it.")
GRANTS_UNREADABLE = ("The director's .factory/authority.toml cannot be read, so every session counts as unattended and nothing is "
                     "granted: say so first; factory doctor names the line.")
NOT_SET_UP = "Factory: not set up in this project. Run factory:setup to set it up."
UNATTENDED = ("Unattended: decide what you can undo, record it with factory assume and continue. Park only for a "
              "class-I action (factory authority show), a high-tier run or a principle conflict; for new scope, an "
              "intent mismatch or a spec contradiction, record the narrowest reading with factory assume <id> "
              "--session <s> <<'TEXT' (the words on the next line) and continue.")


def installed_path(ctx: Context) -> Path:
    return ctx.state / INSTALLED_FILE


def read_installed(ctx: Context) -> dict | None:
    """The installed.json document, or None when setup has not run."""
    path = installed_path(ctx)
    if not path.is_file():
        return None
    doc = read_json(path)
    if not isinstance(doc, dict):
        raise FactoryError("corrupt_json", f"{path} is not a JSON object")
    empty = {"created": [], "allow": [], "deny": [], "extraKnownMarketplaces": {}, "enabledPlugins": {}}
    if "profile" in doc and (doc["profile"] != "portable" or "pending_settings" in doc
                             or doc.get("settings_added") != empty):
        raise FactoryError("corrupt_json", f"{path} has an unknown profile or conflicting host settings")
    return doc


def portable(ctx: Context) -> bool:
    """A portable installation owns no host settings."""
    return (read_installed(ctx) or {}).get("profile") == "portable"


def _intent_version(ctx: Context) -> int:
    """Line count of intent/log.jsonl (ARCHITECTURE.md AD-6); 0 when absent."""
    log = ctx.state / "intent" / "log.jsonl"
    if not log.is_file():
        return 0
    text = log.read_text(encoding="utf-8")
    return sum(1 for line in text.splitlines() if line.strip())


def _run_counts(ctx: Context) -> tuple[dict[str, int], int, int]:
    """Non-terminal runs per phase, parked runs with a question, and unreadable records."""
    counts: dict[str, int] = {}
    questions = unreadable = 0
    runs_dir = ctx.state / "runs"
    if not runs_dir.is_dir():
        return counts, questions, unreadable
    for path in sorted(runs_dir.glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            unreadable += 1
            continue
        phase = record.get("phase") if isinstance(record, dict) else None
        if not isinstance(phase, str):
            unreadable += 1
            continue
        if phase in TERMINAL_PHASES:
            continue
        counts[phase] = counts.get(phase, 0) + 1
        if phase == "parked" and record.get("question"):
            questions += 1
    return counts, questions, unreadable


def elsewhere(ctx: Context) -> str:
    """Which set-up projects lie in folders of this repository, said where this folder is none: else an agent sets up a second one."""
    if installed_path(ctx).is_file():
        return ""
    try:
        listed = git_names(ctx.project, "ls-files", "-z", "--full-name", "--", f":(top,glob)**/{STATE_DIR}/{INSTALLED_FILE}")
    except FactoryError:
        return ""  # no repository
    names = [name.removesuffix(f"/{STATE_DIR}/{INSTALLED_FILE}") for name in listed]
    return f" Set up in this repository: {', '.join(names[:5])}. To work there, cd to it or pass --project." if names else ""


def _format_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "no active runs"
    known = [p for p in PHASE_ORDER if p in counts]
    extra = sorted(p for p in counts if p not in PHASE_ORDER)
    return ", ".join(f"{p} {counts[p]}" for p in known + extra)


def unattended(ctx: Context, host: str | None = None) -> bool:
    """True for an unattended session; fails closed and never raises.

    Unattended is per Claude Code session (autopilot.py): FACTORY_UNATTENDED=1 in this
    process, or the session `host` (default CLAUDE_CODE_SESSION_ID) is marked in
    .factory/autopilot/sessions.json. overrides.toml and authority.toml are not sources. No
    source can clear another (FACTORY_UNATTENDED=0 does not), and an unreadable mark store or
    grants file counts as unattended for every session.
    """
    if os.environ.get("FACTORY_UNATTENDED") == "1":
        return True
    try:
        config.director_table(ctx)
    except (FactoryError, OSError):
        return True  # an unreadable grants file: no grants, and every session unattended
    host = os.environ.get("CLAUDE_CODE_SESSION_ID", "") if host is None else host
    try:
        sessions = autopilot.marked(ctx)
    except (FactoryError, OSError):
        return True
    return bool(host) and host in sessions


def _grants_unreadable(ctx: Context) -> bool:
    try:
        config.director_table(ctx)
    except (FactoryError, OSError):
        return True
    return False


def says(ctx: Context, what: str) -> bool:
    """Whether a session gets the text that the setting `[session] <what>` stands for (say_back, the list of open choices; offer, what
    could come next): not when the project turned it off, nor in a `claude -p` run, where nobody answers. Claude Code
    documents no sign of such a run; CLAUDE_CODE_ENTRYPOINT is what it sets today, so a run it does not mark gets the text,
    and the last part of SAY_BACK covers a prompt that says to go on alone."""
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli":
        return False
    try:
        return config.load(ctx)["session"][what] is not False
    except (FactoryError, OSError, KeyError, TypeError):
        return True  # broken settings are doctor's to name; the text stays


def _not_set_up(ctx: Context) -> str:
    return "sstack: not set up in this project. Run sstack help to get started." if ctx.prog == "sstack" else NOT_SET_UP


def _state_line(ctx: Context, intent_version: int) -> str:
    """Where the project stands, for a person who asks. Raises on unreadable state; the caller degrades."""
    installed = read_installed(ctx)
    if installed is None:
        return _not_set_up(ctx) + elsewhere(ctx)
    version = installed.get("core_version", "unknown")
    counts, questions, unreadable = _run_counts(ctx)
    line = (
        f"{'Factory' if ctx.prog == 'factory' else ctx.prog} {version}: set up; intent v{intent_version}; "
        f"runs: {_format_counts(counts)}; parked questions: {questions}."
    )
    return line + (f" {unreadable} unreadable run records; run {ctx.prog} doctor." if unreadable else "")


def _status_line(ctx: Context, line: str, intent_version: int, unattended_mode: bool) -> str:
    """One line for SessionStart: where the project stands, and what the session is to do about a request."""
    if line.startswith(_not_set_up(ctx)):
        return line
    if unattended_mode:
        line += f" {GRANTS_UNREADABLE}" if _grants_unreadable(ctx) else ""
        line += f" {UNATTENDED}"
    elif says(ctx, "say_back"):
        line += f" {SAY_BACK}" + (f" {SECOND_LOOK}" if intent_version > 0 else "") + f" {RULINGS}"
    if intent_version > 0:
        # A shared lane's tracked page can still contain withdrawn decisions.
        source = f"`{ctx.prog} intent show`" if ctx.lane else ".factory/intent/INTENT.md"
        line += f" Read {source} before changing behaviour."
    return line


def status(ctx: Context, host: str | None = None) -> dict:
    """{line, state, unattended}: `line` is for the session, `state` its first part, for a person who asks. Never raises: unreadable
    installed state yields the not-set-up line."""
    mode = unattended(ctx, host)
    try:
        version = _intent_version(ctx)
        state = _state_line(ctx, version)
        line = _status_line(ctx, state, version, mode)
    except (FactoryError, OSError, ValueError, AttributeError, TypeError):
        line = state = _not_set_up(ctx)
    if mode and line.startswith(_not_set_up(ctx)):
        line += f" {UNATTENDED}"
    if ctx.prog != "factory":
        # Only translate our own instructions. Paths, versions and session labels are data.
        line = state + line[len(state):].replace("factory ", ctx.prog + " ")
    return {"line": line, "state": state, "unattended": mode}


def hook_output(line: str) -> dict:
    """The SessionStart hook shape: the line goes in as additional context."""
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}


def _hook_event() -> dict:
    """The SessionStart event on stdin, or {} when stdin is closed or none arrives within a second."""
    try:
        if sys.stdin is None or sys.stdin.isatty() or not select.select([sys.stdin], [], [], 1.0)[0]:
            return {}
        event = json.loads(sys.stdin.read() or "{}")
    except (OSError, ValueError):
        return {}
    return event if isinstance(event, dict) else {}


def _status(args: argparse.Namespace, ctx: Context) -> dict:
    if args.work:
        from factory_cli import work_status
        view = work_status.inspect(ctx, args.ticket, args.session)
        detail = args.handoff
        if detail == "auto":
            if "SSTACK_HANDOFF" in os.environ:
                detail = "detailed" if os.environ["SSTACK_HANDOFF"] == "detailed" else "brief"
            else:
                detail = work_status.saved_detail(ctx) or "brief"
        return work_status.brief(view) if detail == "brief" else view
    if args.handoff is not None:
        raise FactoryError("usage", "--handoff requires status --work")
    if args.ticket is not None:
        raise FactoryError("usage", "--ticket requires status --work")
    if args.files:
        from factory_cli import workspace
        return workspace.inspect(ctx)
    if not args.hook:
        return status(ctx)
    event = _hook_event()
    host = str(event.get("session_id") or "") or None
    if host and os.environ.get("FACTORY_UNATTENDED") == "1":
        with contextlib.suppress(FactoryError, OSError):
            autopilot.mark(ctx, host)  # the launched session, again after /clear or a resume
    with contextlib.suppress(FactoryError, OSError):
        if unattended(ctx, host):
            from factory_cli import waker

            waker.beat(ctx, host, "session_start")
    line = status(ctx, host)["line"]
    with contextlib.suppress(FactoryError, OSError, ValueError, KeyError, TypeError):
        from factory_cli import resume  # resume imports modules that import this one

        extra = resume.notes(ctx, host or "", event.get("cwd"))
        line = f"{line} {extra}" if extra else line
    with contextlib.suppress(FactoryError, OSError):
        from factory_cli import assignment
        line += assignment.resume_hint(ctx)
    return hook_output(with_session(ctx, line, host))


def session_arg(label: str | None) -> str:
    """Render a raw label once. A leading dash needs '=' so argparse takes it as the value."""
    if not label:
        return "--session <session>"
    return ("--session=" if label.startswith("-") else "--session ") + shlex.quote(label)


def with_session(ctx: Context, text: str, host: str | None) -> str:
    """Name the --session value, so the agent never invents a label: this session's id, and for a run it claimed under
    another name that one, since the kernel takes no other for it (claims.usable)."""
    if not host:
        return text
    other = "".join(f", but {session_arg(name)} for run {ticket}" for ticket, name in
                    claims.labels(ctx.state / "runs", host).items() if name != host)
    return (f"{text} This session's id is {host}: "
            f"pass {session_arg(host)} to every {ctx.prog} command{other}.")


def register(sub: argparse._SubParsersAction) -> None:
    """Add `status [--hook | --files | --work]`."""
    parser = sub.add_parser("status", help="one status line for SessionStart")
    view = parser.add_mutually_exclusive_group()
    parser.add_argument("--ticket", metavar="ID", help="scope --work to this ticket and unfinished prerequisites")
    parser.add_argument("--session", metavar="S", help="check focus and claims for this session with --work")
    parser.add_argument("--handoff", metavar="MODE", nargs="?", choices=("auto", "brief", "detailed"), const="auto",
                        help="with --work, choose brief, detailed or auto (process setting, private detail, then brief)")
    view.add_argument("--work", action="store_true", help="inspect local ownership, recorded evidence and eligible work")
    view.add_argument("--files", action="store_true", help="inspect live project records and Git visibility by folder")
    view.add_argument("--hook", action="store_true", help="print the SessionStart hook JSON shape")
    parser.set_defaults(func=_status)

"""`factory assume`: record an assumption on a run instead of ending a turn on a question (paper 8).

The assumption goes in the run's history as an `assumption` event. Three places show it to the
director, whose reading of the list stands in for the question: the summary of seal's report, the
body of the pull request `land --remote` opens, and `factory assumed`, which lists every run's. Each
line has a number, and `factory strike` (strike.py) takes a line back by that number.
Class-I actions are never assumed: they are asked (factory authority show).

The words come on stdin: in double quotes on the command line a shell would run what stands between
backticks, and its output would be published.

With `--limits` it records the limits the change adds and keeps, found by the `factory:limits` reader:
a refusal, a cap or a fixed choice nobody asked for is an assumption too, listed under its own name
(pending director sign-off). A list replaces the last one whole, since a limit can be taken out
again, and it stands until the next verdict, since the change may have lost a limit by then.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import timezone
from pathlib import Path

from factory_cli import ask, runs
from factory_cli.common import Context, FactoryError, parse_time

EVENT = "assumption"
LIMITS = "limits"
STRUCK = "struck"  # the director took a line back (strike.py)
DUE = "limits_due"  # verify asked for a list of limits
NONE = "none"  # said, not left out: a forgotten list must not empty the last one
_MARKUP = re.compile(r"([\\`*_\[\]<>~|$&])")
_LINKS = re.compile(r"@|#|\bGH-(?=\d)|:(?=//)")
_HOME = re.compile(r"(^|[^\w.~/-]|://\w*|/mnt/\w)/(?:Users|home)/[^/\s]+")  # not a folder of the project's own


def _assumptions(record: dict) -> list[dict]:
    """The run's assumptions as {at, text}: each text once, in the order recorded."""
    found: dict[str, str] = {}
    for entry in record.get("history") or []:
        text = (entry.get("detail") or {}).get("text") if entry.get("event") == EVENT else None
        if text:
            found.setdefault(text, entry.get("at", ""))
    return [{"at": at, "text": text} for text, at in found.items()]


def _list(record: dict) -> tuple[list[dict], bool]:
    """The run's latest list of limits as {at, text}, and whether it still stands: no verdict came after it."""
    stands = True
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == LIMITS:
            return [{"at": entry.get("at", ""), "text": text} for text in (entry.get("detail") or {}).get("limits") or []], stands
        stands = stands and entry.get("event") != "verdict"
    return [], stands


def _limits(record: dict) -> list[dict]:
    """The limits the change adds and keeps, as {at, text}: the latest list while it stands."""
    found, stands = _list(record)
    return found if stands else []


def missing(record: dict) -> bool:
    """True when verify asked for a list of limits with its last verdict and none was recorded since."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") in (DUE, LIMITS, "verdict"):
            return entry["event"] == DUE
    return False


def outdated(record: dict) -> bool:
    """True when the latest list names a limit and a verdict came after it: a new list is due."""
    found, stands = _list(record)
    return bool(found) and not stands


def texts(record: dict, limit: bool = False) -> list[str]:
    return [entry["text"] for entry in (_limits(record) if limit else _assumptions(record))]


def lines(record: dict) -> list[dict]:
    """What the run decided alone as {n, at, text, limit}, numbered as the report shows it: what it assumed, then the
    limits it adds. A line the director struck also says what holds instead."""
    struck = {entry["detail"]["text"]: entry["detail"]["instead"] for entry in record.get("history") or []
              if entry.get("event") == STRUCK}
    said = [(entry, False) for entry in _assumptions(record)] + [(entry, True) for entry in _limits(record)]
    return [{"n": n, **entry, "limit": limit, **({"struck": struck[entry["text"]]} if entry["text"] in struck else {})}
            for n, (entry, limit) in enumerate(said, 1)]


def sentence(record: dict) -> str:
    """What seal's summary says; empty when the run assumed nothing and added no limit."""
    said = ""
    for name, limit in (("Assumed", False), ("Limits added", True)):
        found = [f"{line['n']}. {line['text'].rstrip('.')}" for line in lines(record) if line["limit"] == limit]
        if limit and not found and missing(record):
            found = ["not listed"]  # nobody looked is not nothing found
        said += f" {name}: {'; '.join(found)}." if found else ""
    return said + (" The director changes one by striking its number." if lines(record) else "")


def _plain(text: str) -> str:
    """The words as they are, with nothing GitHub acts on: no markup, nobody named, no issue linked or closed (a
    zero-width space breaks those, as Renovate's release notes do), and no home folder."""
    words = _HOME.sub(r"\1~", text.replace(str(Path.home()), "~"))
    return _LINKS.sub(lambda match: f"{match[0]}&#8203;", _MARKUP.sub(r"\\\1", words))


def paragraphs(record: dict) -> list[str]:
    """The lines a pull request body opens with; none when the run assumed nothing and added no limit."""
    body: list[str] = []
    for name, limit in (("Assumed, instead of asking:", False), ("Limits this change adds:", True)):
        found = [f"{line['n']}. {_plain(line['text'])}" for line in lines(record) if line["limit"] == limit]
        body += [name, "", *found, ""] if found else []
    body += ["The director changes one by striking its number, in a review or in a session.", ""] if body else []
    unlisted = ["Limits this change adds: not listed. Verify asked for the list and none was recorded.", ""] * missing(record)
    return body + unlisted


def given() -> str:
    """The words on standard input, which no shell reads; none at a terminal."""
    return "" if sys.stdin.isatty() else sys.stdin.read()


def _listed(given: str) -> list[str]:
    """One limit a line, each once; a dash in front keeps a line from looking like a command."""
    lines = [ask.one_line(line.strip().removeprefix("- ")) for line in given.split("\n")]
    found = [line for line in dict.fromkeys(lines) if line]
    if not found:
        raise FactoryError("empty_list", f"--limits reads the list on stdin, one limit a line; '{NONE}' says there is none")
    return [] if found == [NONE] else found


def _assume(args: argparse.Namespace, ctx: Context) -> dict:
    if args.limits:
        event, detail = LIMITS, {"limits": _listed(given())}
    else:
        event, detail = EVENT, {"text": ask.one_line(given() if args.text is None else args.text)}
        if not detail["text"]:
            raise FactoryError("invalid_assumption", f"give the assumption on standard input: factory assume {args.ticket} "
                               f"--session {args.session} <<'TEXT', the words on the next line, then TEXT")
    record = runs.log_event(ctx, runs._check_ticket(args.ticket), args.session, event, detail)
    return {"ticket": args.ticket, "assumptions": texts(record), "limits": texts(record, limit=True)}


def _since(value: str | None) -> str:
    """A day or a time as the Z timestamp the history uses, so the two compare as text."""
    if not value:
        return ""
    try:
        moment = parse_time(value if "T" in value else f"{value}T00:00:00Z")
        moment = moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise FactoryError("invalid_since", f"--since takes a day (2026-01-31) or a time, UTC unless it names an "
                           f"offset, not {value!r}") from exc
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _assumed(args: argparse.Namespace, ctx: Context) -> dict:
    since, found = _since(args.since), []
    for record in runs.list_runs(ctx):
        recent = [line for line in lines(record) if line["at"] >= since]
        assumptions, limits = ([{key: value for key, value in line.items() if key != "limit"} for line in recent if line["limit"] == limit]
                               for limit in (False, True))
        if recent:
            found.append({"ticket": record["ticket"], "phase": record["phase"], "assumptions": assumptions, "limits": limits})
    return {"runs": sorted(found, key=lambda run: max(e["at"] for e in run["assumptions"] + run["limits"]), reverse=True)}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `assume ID --session S [--text T | --limits]` and `assumed [--since T]`."""
    parser = sub.add_parser("assume", help="record an assumption, read from stdin, on a run instead of ending the turn on a question")
    parser.add_argument("ticket")
    parser.add_argument("--session", required=True, help="the claiming session id")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--text", help="the assumption, fit for a pull request, when it is not on stdin; in double quotes a "
                                     "shell runs what stands between backticks")
    what.add_argument("--limits", action="store_true",
                      help="read from stdin the limits the change adds and keeps, a line each: what it refuses, caps or "
                           "decides, and the file; the list replaces the last one, 'none' empties it")
    parser.set_defaults(func=_assume)
    listing = sub.add_parser("assumed", help="what the runs assumed instead of asking and the limits they added, the latest first")
    listing.add_argument("--since", metavar="TIME", help="only from this day (2026-01-31) or time on, UTC unless it names an offset")
    listing.set_defaults(func=_assumed)

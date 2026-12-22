"""`factory assume`: record an assumption on a run instead of ending a turn on a question (paper 8).

The assumption goes in the run's history as an `assumption` event. Three places show it to the
director, whose reading of the list stands in for the question: the summary of seal's report, the
body of the pull request `land --remote` opens, and `factory assumed`, which lists every run's.
Class-I actions are never assumed: they are asked (factory authority show).

With `--limit` the text is a limit the change adds and keeps, found by the `factory:limits` reader:
a refusal, a cap or a fixed choice nobody asked for is an assumption too, listed under its own name
(pending director sign-off).
"""

from __future__ import annotations

import argparse

from factory_cli import ask, runs
from factory_cli.common import Context, FactoryError, parse_time

EVENT = "assumption"


def _events(record: dict, limit: bool = False) -> list[dict]:
    """The run's assumptions, or the limits it added, as {at, text}: each text once, in the order recorded."""
    found: dict[str, str] = {}
    for entry in record.get("history") or []:
        detail = entry.get("detail") if entry.get("event") == EVENT else None
        if detail and detail.get("text") and bool(detail.get("limit")) == limit:
            found.setdefault(detail["text"], entry.get("at", ""))
    return [{"at": at, "text": text} for text, at in found.items()]


def texts(record: dict, limit: bool = False) -> list[str]:
    return [entry["text"] for entry in _events(record, limit)]


def sentence(record: dict) -> str:
    """What seal's summary says; empty when the run assumed nothing and added no limit."""
    said = (("Assumed", texts(record)), ("Limits added", texts(record, limit=True)))
    return "".join(f" {name}: {'; '.join(text.rstrip('.') for text in lines)}." for name, lines in said if lines)


def paragraphs(record: dict) -> list[str]:
    """The lines a pull request body opens with; none when the run assumed nothing and added no limit."""
    said = (("Assumed, instead of asking:", texts(record)), ("Limits this change adds:", texts(record, limit=True)))
    return [line for name, lines in said if lines for line in (name, "", *(f"- {text}" for text in lines), "")]


def _assume(args: argparse.Namespace, ctx: Context) -> dict:
    text = ask.one_line(args.text)
    if not text:
        raise FactoryError("invalid_assumption", "--text must state the assumption")
    detail = {"text": text, "limit": True} if args.limit else {"text": text}
    record = runs.log_event(ctx, runs._check_ticket(args.ticket), args.session, EVENT, detail)
    return {"ticket": args.ticket, "assumptions": texts(record), "limits": texts(record, limit=True)}


def _since(value: str | None) -> str:
    """A day or a time as the Z timestamp the history uses, so the two compare as text."""
    if not value:
        return ""
    try:
        moment = parse_time(value if "T" in value else f"{value}T00:00:00Z")
    except ValueError as exc:
        raise FactoryError("invalid_since", f"--since takes a day (2026-01-31) or a UTC time, not {value!r}") from exc
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _assumed(args: argparse.Namespace, ctx: Context) -> dict:
    since, found = _since(args.since), []
    for record in runs.list_runs(ctx):
        assumptions, limits = ([entry for entry in _events(record, limit) if entry["at"] >= since] for limit in (False, True))
        if assumptions or limits:
            found.append({"ticket": record["ticket"], "phase": record["phase"], "assumptions": assumptions, "limits": limits})
    return {"runs": sorted(found, key=lambda run: max(e["at"] for e in run["assumptions"] + run["limits"]), reverse=True)}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `assume ID --session S --text T [--limit]` and `assumed [--since T]`."""
    parser = sub.add_parser("assume", help="record an assumption on a run instead of ending the turn on a question")
    parser.add_argument("ticket")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--text", required=True, help="the assumption, one line, fit for a pull request")
    parser.add_argument("--limit", action="store_true",
                        help="the text is a limit the change adds and keeps: what it refuses, caps or decides, and the file")
    parser.set_defaults(func=_assume)
    listing = sub.add_parser("assumed", help="what the runs assumed instead of asking and the limits they added, the latest first")
    listing.add_argument("--since", metavar="TIME", help="only from this day (2026-01-31) or UTC time on")
    listing.set_defaults(func=_assumed)

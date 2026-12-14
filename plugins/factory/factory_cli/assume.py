"""`factory assume`: record an assumption on a run instead of ending a turn on a question (paper 8).

The assumption goes in the run's history as an `assumption` event; the report lists it, and
the director's reading of the list stands in for the question. Class-I actions are never
assumed: they are asked (factory authority show).
"""

from __future__ import annotations

import argparse

from factory_cli import ask, runs
from factory_cli.common import Context, FactoryError


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    text = ask.one_line(args.text)
    if not text:
        raise FactoryError("invalid_assumption", "--text must state the assumption")
    record = runs.log_event(ctx, runs._check_ticket(args.ticket), args.session, "assumption", {"text": text})
    listed = [e["detail"]["text"] for e in record["history"] if e.get("event") == "assumption"]
    return {"ticket": args.ticket, "assumptions": listed}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `assume ID --session S --text T`."""
    parser = sub.add_parser("assume", help="record an assumption on a run instead of ending the turn on a question")
    parser.add_argument("ticket")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--text", required=True, help="the assumption, one line")
    parser.set_defaults(func=_handle)

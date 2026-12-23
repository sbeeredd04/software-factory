"""`factory retire`: a frozen example that a newer ruling contradicts stops counting (AD-7, pending director sign-off).

An example freezes what was wanted then, the agent's own picks included. When the director strikes such a pick or rules
otherwise, every later verify would still defend the old one, and nobody may edit a frozen example. retire takes it out of
the checks and names the ruling that holds instead; the run that needed it lists it for the director among the earlier tests
it overturns. The file and its lock stay as they are. It is refused without a ruling newer than the run that froze the
example, and in an unattended session, which parks instead.
"""

from __future__ import annotations

import argparse
import re

from factory_cli import intent, project, runs, tickets
from factory_cli.common import Context, FactoryError

RETIRED = "retired"
_RULINGS = ("principle", "decision", "preference")
_CHECK = re.compile(r"(?:^regress |/tickets/)([^/]+)/(examples/.+)$")  # a frozen example as verify names it


def _events(record: dict | None) -> list[dict]:
    return [entry["detail"] for entry in (record or {}).get("history") or [] if entry.get("event") == RETIRED]


def retired(ctx: Context, owner: str) -> dict[str, str]:
    """{example: why} for the frozen examples of a ticket that no longer count."""
    return {event["example"]: f"retired: {event['entry']} holds instead" for event in _events(runs.load(ctx, owner))}


def lines(ctx: Context, ticket: str) -> list[str]:
    """What this run retired, as the report lists it."""
    return [f"{event['example'].removeprefix('examples/')}, a frozen example of {record['ticket']}, no longer holds: "
            f"{event['text'].rstrip('.')} ({event['entry']})"
            for record in runs.list_runs(ctx) for event in _events(record) if event["by"] == ticket]


def _newer(ctx: Context, record: dict | None) -> list[dict]:
    """The rulings in force that were made after the run began, the latest last."""
    began = ((record or {}).get("history") or [{}])[0].get("at", "")
    return [entry for entry in intent.current(intent.read_entries(ctx))[0]
            if entry.get("type") in _RULINGS and entry.get("at", "") >= began]


def hint(ctx: Context, ticket: str, session: str, evidence: list[dict]) -> str:
    """What to do about a failing frozen example when a newer ruling may be the reason; empty when none can be."""
    for entry in evidence:
        found = _CHECK.search(entry["check"]) if entry["result"] == "fail" else None
        newer = _newer(ctx, runs.load(ctx, found[1])) if found and not project.unattended(ctx) else []
        if newer:
            name = f"{found[1]}/{found[2].removeprefix('examples/')}"
            return (f"This change broke {name}, unless the director has ruled the opposite of what it checks since (the newest ruling "
                    f"is {newer[-1]['id']}: {newer[-1]['text'][:120]}). Only then: factory retire {ticket} {name} --entry "
                    f"{newer[-1]['id']} --session {session}, and verify again; the report lists it.")
    return ""


def retire(ctx: Context, ticket: str, example: str, entry: str, session: str) -> dict:
    if project.unattended(ctx):
        raise FactoryError("attended_only", "a frozen example is retired in the director's own session, not in an unattended one; park the run")
    owner, _, name = example.partition("/")
    rel = f"{tickets.EXAMPLES}/{name.removeprefix(f'{tickets.EXAMPLES}/')}"
    record = runs.load(ctx, tickets.validate_id(owner))
    if record is None or rel not in tickets.hash_examples(tickets.ticket_dir(ctx, owner)):
        raise FactoryError("not_found", f"no run of {owner} has a frozen example {rel}; name it as <ticket>/<file>")
    ruling = {known["id"]: known for known in _newer(ctx, record)}.get(entry)
    if ruling is None:
        raise FactoryError("no_ruling", f"{entry} is not a principle, decision or preference in force that is newer than the run of "
                           f"{owner}; a frozen example gives way only to what the director ruled since")
    runs._check_session(ctx, runs._check_ticket(ticket), session)  # the run at work, whose report lists it
    if rel not in retired(ctx, owner):
        runs.note(ctx, owner, RETIRED, {"example": rel, "entry": entry, "text": ruling["text"], "by": ticket})
    return {"ticket": owner, "example": rel, "holds_instead": ruling["text"], "next_step": f"factory verify {ticket} --session {session}"}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `retire ID TICKET/EXAMPLE --entry I --session S`."""
    parser = sub.add_parser("retire", help="take a frozen example out of the checks because a newer ruling of the director says the opposite")
    parser.add_argument("ticket", help="the run at work, whose report lists it")
    parser.add_argument("example", help="the example as <ticket>/<file>, the ticket that froze it first")
    parser.add_argument("--entry", required=True, help="the ruling that holds instead, such as I12")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.set_defaults(func=lambda args, ctx: retire(ctx, args.ticket, args.example, args.entry, args.session))

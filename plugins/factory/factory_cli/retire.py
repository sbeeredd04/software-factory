"""`factory retire`: a frozen example that a newer ruling contradicts stops counting (AD-7, pending director sign-off).

An example freezes what was wanted then, the agent's own picks included. When the director strikes such a pick or rules
otherwise, every later verify would still defend the old one, and nobody may edit a frozen example. retire takes it out of
the checks and names the ruling that holds instead; the run that needed it lists it for the director among the earlier tests
it overturns, and a strike of that line puts the example back into the checks. The file and its lock stay as they are. It is
refused without a ruling since the run that froze the example began, a rule that a strike named since included, and in an
unattended session, which parks instead.
"""

from __future__ import annotations

import argparse
import re
import shlex

from factory_cli import assume, intent, project, runs, tickets
from factory_cli.common import Context, FactoryError

RETIRED = "retired"
SHOWN = 5  # rulings the brief names
RULINGS = ("principle", "decision", "preference")
_CHECK = re.compile(r"(?:^regress |/tickets/)([^/]+)/(examples/.+)$")  # a frozen example as verify names it


def _events(record: dict | None) -> list[dict]:
    return [entry["detail"] for entry in (record or {}).get("history") or [] if entry.get("event") == RETIRED]


def _line(owner: str, event: dict) -> str:
    """A retirement as the report of the run that needed it lists it."""
    return (f"{event['example'].removeprefix('examples/')}, a frozen example of {owner}, no longer holds: "
            f"{event['text'].rstrip('.')} ({event['entry']})")


def _taken_back(ctx: Context, owner: str, event: dict) -> str | None:
    """What holds instead once the director struck this retirement from the list of the run that needed it."""
    return assume.struck(runs.load(ctx, event["by"])).get(_line(owner, event))


def retired(ctx: Context, owner: str) -> dict[str, str]:
    """{example: why} for the frozen examples of a ticket that no longer count. A retirement the director struck is none."""
    return {event["example"]: f"retired: {event['entry']} holds instead" for event in _events(runs.load(ctx, owner))
            if _taken_back(ctx, owner, event) is None}


def lines(ctx: Context, ticket: str) -> list[str]:
    """What this run retired, as the report lists it; a struck one too, since a line keeps its number."""
    return [_line(record["ticket"], event) for record in runs.list_runs(ctx) for event in _events(record) if event["by"] == ticket]


def _newer(ctx: Context, record: dict | None) -> list[dict]:
    """The rulings in force that the director made since this run began, so that its examples give way to them: the rule of a
    line struck since, on whichever run and however long the rule has been on record, then the later entries, the latest first."""
    began = ((record or {}).get("history") or [{}])[0].get("at", "")
    struck = {rule for run in runs.list_runs(ctx) for rule in assume.struck(run, began).values()}
    rulings = [entry for entry in intent.current(intent.read_entries(ctx))[0] if entry.get("type") in RULINGS]
    return ([entry for entry in rulings if entry.get("text") in struck]
            + [entry for entry in rulings if entry.get("text") not in struck and entry.get("at", "") >= began][::-1])


def hint(ctx: Context, ticket: str, session: str, evidence: list[dict]) -> str:
    """What to do about a failing frozen example when a ruling of the director may be the reason: the rulings since, and the
    command. For an earlier ticket's example with no ruling since, how one is recorded: the new ask may be what says the
    opposite. Empty in an unattended session, which parks, and for the run's own example with no ruling since."""
    for entry in evidence if not project.unattended(ctx) else []:
        found = _CHECK.search(entry["check"]) if entry["result"] == "fail" else None
        newer = _newer(ctx, runs.load(ctx, found[1])) if found else []
        name = f"{found[1]}/{found[2].removeprefix('examples/')}" if found else ""
        retire = f"factory retire {ticket} {shlex.quote(name)} --entry %s --session {session}"
        if newer:
            said = "; ".join(f"{entry['id']}: {entry['text'][:120]}" for entry in newer[:SHOWN])
            more = f"; {len(newer) - SHOWN} more in factory intent show" if len(newer) > SHOWN else ""
            which = newer[0]["id"] if len(newer) == 1 else "ID"
            return (f"This change broke {name}, unless the director has ruled the opposite of what it checks since (the rulings "
                    f"since are {said}{more}). Only then: {retire % which}"
                    f"{'' if len(newer) == 1 else ', with the id of that ruling'}, and verify again; the report lists it.")
        if found and found[1] != ticket:
            return (f"This change broke {name}, a frozen example of the earlier ticket {found[1]}. Fix the change, unless the director "
                    "has said the opposite of what the example checks, as the ask of this ticket may. Then record their words: factory "
                    "intent append --type decision <<'TEXT', a line `- <the director's words>`, then TEXT; then "
                    f"{retire % '<the id it prints>'}, and verify again; the report lists it for the director. Only for words the "
                    "director gave, never for a reading of your own.")
    return ""


def retire(ctx: Context, ticket: str, example: str, entry: str, session: str) -> dict:
    if project.unattended(ctx):
        raise FactoryError("attended_only", "a frozen example is retired in the director's own session, not in an unattended one; park the run")
    owner, _, name = example.partition("/")
    rel = f"{tickets.EXAMPLES}/{name.removeprefix(f'{tickets.EXAMPLES}/')}"
    record = runs.load(ctx, tickets.validate_id(owner))
    lock = tickets.lock_id(ctx, owner)
    if record is None or not lock or rel not in tickets.hash_examples(tickets.ticket_dir(ctx, owner)):
        raise FactoryError("not_found", f"no run of {owner} has a frozen example {rel}; name it as <ticket>/<file>")
    ruling = {known["id"]: known for known in _newer(ctx, record)}.get(entry)
    if ruling is None:
        raise FactoryError("no_ruling", f"{entry} is not a principle, decision or preference in force that is newer than the run of "
                           f"{owner}; a frozen example gives way only to what the director ruled since")
    runs._check_session(ctx, runs._check_ticket(ticket), session)  # the run at work, whose report lists it
    event = {"example": rel, "entry": entry, "text": ruling["text"], "by": ticket, "lock": lock}  # the lock holds, less this one
    instead = _taken_back(ctx, owner, event)
    if instead is not None:
        raise FactoryError("no_ruling", f"the director struck this retirement from the list of {ticket}: {instead}")
    if rel not in retired(ctx, owner):
        runs.note(ctx, owner, RETIRED, event)
    return {"ticket": owner, "example": rel, "holds_instead": ruling["text"], "next_step": f"factory verify {ticket} --session {session}"}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `retire ID TICKET/EXAMPLE --entry I --session S`."""
    parser = sub.add_parser("retire", help="take a frozen example out of the checks because a newer ruling of the director says the opposite")
    parser.add_argument("ticket", help="the run at work, whose report lists it")
    parser.add_argument("example", help="the example as <ticket>/<file>, the ticket that froze it first")
    parser.add_argument("--entry", required=True, help="the ruling that holds instead, such as I12")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.set_defaults(func=lambda args, ctx: retire(ctx, args.ticket, args.example, args.entry, args.session))

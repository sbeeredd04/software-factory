"""`factory retire`: a frozen example that a newer ruling contradicts stops counting (AD-7, pending director sign-off).

An example freezes what was wanted then, the agent's own picks included. When the director strikes such a pick or rules
otherwise, every later verify would still defend the old one, and nobody may edit a frozen example. retire takes it out of
the checks and names the ruling that holds instead; the run that needed it lists it for the director among the earlier tests
it overturns, and a strike of that line puts the example back into the checks. The file and its lock stay as they are. It is
refused without a ruling since the run that froze the example began, a rule that a strike named since included, and in an
unattended session, which parks instead.

A reviewer's finding (factory finding add) is a check of the same kind: a model's reading of what is right, rerun by every
verify. Two reviews can ask for opposite things, and the director can want neither. So `retire --finding N` takes one out in the
same way, for a ruling made since it was filed.
"""

from __future__ import annotations

import argparse
import re
import shlex

from factory_cli import assume, intent, project, runs, tickets
from factory_cli.common import Context, FactoryError

RETIRED = "retired"
OVERRULED = "finding_retired"
SHOWN = 5  # rulings the brief names
RULINGS = ("principle", "decision", "preference")
_FINDING = re.compile(r"finding (\d+)\Z")  # as findings.evidence names it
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


def _finding_line(event: dict) -> str:
    return f"finding {event['finding']} of a review no longer holds ({event['claim'].rstrip('.')}): {event['text'].rstrip('.')} ({event['entry']})"


def _overruled(record: dict | None) -> list[dict]:
    return [entry["detail"] for entry in (record or {}).get("history") or [] if entry.get("event") == OVERRULED]


def overruled(record: dict | None) -> dict[int, str]:
    """{number: why} for the findings of a run that a ruling since took out. One whose line the director struck is none."""
    struck = assume.struck(record)
    return {event["finding"]: f"retired: {event['entry']} holds instead" for event in _overruled(record) if _finding_line(event) not in struck}


def lines(ctx: Context, ticket: str) -> list[str]:
    """What this run retired, as the report lists it; a struck one too, since a line keeps its number."""
    return ([_line(record["ticket"], event) for record in runs.list_runs(ctx) for event in _events(record) if event["by"] == ticket]
            + [_finding_line(event) for event in _overruled(runs.load(ctx, ticket))])


def _newer(ctx: Context, record: dict | None) -> list[dict]:
    """The rulings in force that the director made since this run began, so that its examples give way to them."""
    return _since(ctx, ((record or {}).get("history") or [{}])[0].get("at", ""))


def _since(ctx: Context, began: str) -> list[dict]:
    """The rulings in force made since then: the rule of a line struck since, on whichever run and however long the rule has been
    on record, then the later entries, the latest first."""
    struck = {rule for run in runs.list_runs(ctx) for rule in assume.struck(run, began).values()}
    rulings = [entry for entry in intent.current(intent.read_entries(ctx))[0] if entry.get("type") in RULINGS]
    return ([entry for entry in rulings if entry.get("text") in struck]
            + [entry for entry in rulings if entry.get("text") not in struck and entry.get("at", "") >= began][::-1])


def _filed(record: dict | None, number: int) -> dict | None:
    """The history entry of a finding that blocks, or that nobody has settled yet."""
    from factory_cli import findings  # it imports this module
    return next((record["history"][at] for at, detail in findings.recorded(record or {})
                 if detail["n"] == number and detail["status"] in ("blocking", findings.PROVEN)), None)


def _finding_hint(ctx: Context, ticket: str, session: str, number: int) -> str:
    newer = _since(ctx, _filed(runs.load(ctx, ticket), number)["at"])
    said = "; ".join(f"{entry['id']}: {entry['text'][:120]}" for entry in newer[:SHOWN])
    record = "" if newer else "record their words first (factory intent append --type decision <<'TEXT', a line `- <their words>`, then TEXT), then "
    return (f"Finding {number} still fails: fix it. Where it asks for the opposite of another finding, or for what only the director can settle, "
            f"their word decides{f' (the rulings since are {said})' if newer else ', so ask them'}: {record}factory retire {ticket} --finding {number} "
            f"--entry {newer[0]['id'] if len(newer) == 1 else 'ID'} --session {session}, and verify again; the report lists it.")


def hint(ctx: Context, ticket: str, session: str, evidence: list[dict]) -> str:
    """What to do about a failing frozen example when a ruling of the director may be the reason: the rulings since, and the
    command. For an earlier ticket's example with no ruling since, how one is recorded: the new ask may be what says the
    opposite. Empty in an unattended session, which parks, and for the run's own example with no ruling since."""
    for entry in evidence if not project.unattended(ctx) else []:
        filed = _FINDING.match(entry["check"]) if entry["result"] == "fail" else None
        if filed:
            return _finding_hint(ctx, ticket, session, int(filed[1]))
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


def retire_finding(ctx: Context, ticket: str, number: int, entry: str, session: str) -> dict:
    if project.unattended(ctx):
        raise FactoryError("attended_only", "a finding is retired in the director's own session, not in an unattended one; park the run")
    record = runs.load(ctx, runs._check_ticket(ticket))
    filed = _filed(record, number)
    if filed is None:
        raise FactoryError("not_found", f"run '{ticket}' has no open finding {number}; factory finding list {ticket} shows what it has")
    ruling = {known["id"]: known for known in _since(ctx, filed["at"])}.get(entry)
    if ruling is None:
        raise FactoryError("no_ruling", f"{entry} is not a principle, decision or preference in force that is newer than finding {number}; "
                           "a finding gives way only to what the director ruled since")
    runs._check_session(ctx, ticket, session)
    event = {"finding": number, "claim": filed["detail"]["claim"], "entry": entry, "text": ruling["text"]}
    instead = assume.struck(record).get(_finding_line(event))
    if instead is not None:
        raise FactoryError("no_ruling", f"the director struck this retirement from the list of {ticket}: {instead}")
    if number not in overruled(record):
        runs.note(ctx, ticket, OVERRULED, event)
    command = "review" if record["phase"] == "integrate" else "verify"  # not settled yet, or already sent back
    return {"ticket": ticket, "finding": number, "holds_instead": ruling["text"], "next_step": f"factory {command} {ticket} --session {session}"}


def _retire(args: argparse.Namespace, ctx: Context) -> dict:
    if args.finding is not None:
        return retire_finding(ctx, args.ticket, args.finding, args.entry, args.session)
    return retire(ctx, args.ticket, args.example, args.entry, args.session)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `retire ID TICKET/EXAMPLE --entry I --session S`, or with `--finding N` in place of the example."""
    parser = sub.add_parser("retire", help="take a frozen example or a reviewer's finding out of the checks because a newer ruling of the director says the opposite")
    parser.add_argument("ticket", help="the run at work, whose report lists it")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("example", nargs="?", help="the example as <ticket>/<file>, the ticket that froze it first")
    which.add_argument("--finding", type=int, metavar="N", help="a finding of this run that blocks or is not settled, by its number")
    parser.add_argument("--entry", required=True, help="the ruling that holds instead, such as I12")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.set_defaults(func=_retire)

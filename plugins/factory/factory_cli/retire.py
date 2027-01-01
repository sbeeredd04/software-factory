"""`factory retire`: a frozen example that a newer ruling contradicts stops counting (AD-7, pending director sign-off).

An example freezes what was wanted then, the agent's own picks included. When the director strikes such a pick or rules
otherwise, every later verify would still defend the old one, and nobody may edit a frozen example. retire takes it out of
the checks and names the ruling that holds instead; the run that needed it lists it for the director among the earlier tests
it overturns, and a strike of that line puts the example back into the checks. The file and its lock stay as they are. It is
refused without a ruling since the run that froze the example began, a rule that a strike named since included, and in an
unattended session, which parks instead.

A reviewer's finding (factory finding add) is a check of the same kind: a model's reading of what is right, rerun by every
verify. Two reviews can ask for opposite things, and the director can want neither. So `retire --finding N` takes one out in the
same way, for a ruling made since it was filed. Where nothing is left for the director to settle, because the fault is gone and only
the test asks for more, another fresh reviewer takes it back (findings.withdraw); it is listed and struck in the same way.
"""

from __future__ import annotations

import argparse
import re
import shlex
from collections.abc import Iterator
from contextlib import contextmanager

from factory_cli import assume, intent, project, runs, tickets
from factory_cli.common import Context, FactoryError

RETIRED = "retired"
OVERRULED = "finding_retired"
SHOWN = 5  # rulings the brief names
_FINDING = re.compile(r"finding (\d+)\Z")  # as findings.evidence names it
_CHECK = re.compile(r"(?:^regress |/tickets/)([^/]+)/(examples/.+)\Z", re.DOTALL)  # a frozen example as verify names it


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


def handoff(ticket: str, records: list[dict], view: dict) -> list[dict]:
    """Retirements live on the earlier owner. A strike lives on the run that set the file aside."""
    record = next((r for r in records if r.get("ticket") == ticket), None)
    if record is None:
        return []
    struck = assume.struck(record)
    active = {e.get("id"): e.get("text") for e in view.get("active", ()) if e.get("type") in intent.RULINGS}
    files = {}
    for owner in records:
        name = owner.get("ticket")
        for item in owner.get("history") or ():
            if item.get("event") != RETIRED:
                continue
            event = item.get("detail")
            if not isinstance(event, dict) or event.get("by") != ticket:
                continue
            path = event.get("example")
            if (not isinstance(name, str) or not tickets._valid_id(name)
                    or not isinstance(path, str) or not path.startswith("examples/") or not path.isprintable()
                    or any(part in ("", ".", "..") for part in path.split("/"))
                    or not all(isinstance(event.get(k), str) for k in ("entry", "text"))):
                continue
            if _line(name, event) in struck:
                continue
            row = {"ticket": name, "example": path}
            if active.get(event["entry"]) == event["text"]:
                row["entry"] = event["entry"]
            files[name, path] = row
    return list(files.values())


def _example(ticket: str, item: dict) -> tuple[str, str] | None:
    """Recognize only kernel labels for this ticket and its regressions."""
    label = item.get("check") if isinstance(item, dict) else None
    found = _CHECK.search(label) if isinstance(label, str) else None
    if found:
        owner, example = found.groups()
        if label in (f".factory/tickets/{ticket}/{example}", f"regress {owner}/{example}") and tickets._valid_id(owner):
            return owner, example
    return None


@contextmanager
def current_failures(ctx: Context, ticket: str, session: str, evidence: list[dict]) -> Iterator[None]:
    """Keep retirements stable from the final check of failed examples through the attempt charge."""
    failed = [(item, key) for item in evidence if item["result"] == "fail" and (key := _example(ticket, item))]
    if not failed:
        yield
        return
    with intent.rule_lock(ctx, shared=True):
        gone = {owner: retired(ctx, owner) for owner in {key[0] for _, key in failed}}
        for item, (owner, example) in failed:
            if reason := gone[owner].get(example):
                item.update(result="skipped", detail=f"{reason}. This check failed during verification and no longer counts.")
        if not any(item["result"] == "fail" for item in evidence):
            raise FactoryError("examples_changed", "All failing examples were retired during verification. No attempt was spent. "
                               f"Run factory verify {ticket} --session {shlex.quote(session)} again.")
        yield


def examples_changed(ctx: Context, ticket: str) -> bool:
    """A retirement leaves the lock intact. Compare only examples named by the last kernel pass, including regressions."""
    history = (runs.load(ctx, ticket) or {}).get("history") or []
    last = runs._last_pass(history)
    detail = history[last]["detail"] if last >= 0 else {}
    if detail.get("kernel_checks") is not True:
        return False
    by_owner: dict[str, dict[str, str]] = {}
    for item in detail.get("evidence") or []:
        if not (key := _example(ticket, item)):
            continue
        owner, example = key
        if owner not in by_owner:
            by_owner[owner] = retired(ctx, owner)
        was_retired = item.get("result") == "skipped" and str(item.get("detail")).startswith("retired: ")
        if was_retired != (example in by_owner[owner]):
            return True
    return False


def _finding_line(event: dict) -> str:
    claim, text = event["claim"].rstrip("."), event["text"].rstrip(".")
    if "entry" not in event:
        return f"another reviewer took back finding {event['finding']} of a review ({claim}): {text}"
    return f"finding {event['finding']} of a review no longer holds ({claim}): {text} ({event['entry']})"


def _overruled(record: dict | None) -> list[dict]:
    return [entry["detail"] for entry in (record or {}).get("history") or [] if entry.get("event") == OVERRULED]


def overruled(record: dict | None) -> dict[int, str]:
    """{number: why} for the findings of a run that a ruling since or another reviewer took out. One whose line the director struck is
    none."""
    struck = assume.struck(record)
    return {event["finding"]: f"retired: {event['entry']} holds instead" if "entry" in event else f"taken back by another reviewer: {event['text']}"
            for event in _overruled(record) if _finding_line(event) not in struck}


def take_out(ctx: Context, ticket: str, event: dict) -> None:
    """Note that a finding no longer counts, unless the director struck that: for a ruling the line that names it, for a reviewer's word
    any line about this finding, since other words would say the same."""
    record = runs.load(ctx, ticket)
    struck, line = assume.struck(record), _finding_line(event)
    said = [_finding_line(past) for past in _overruled(record) if past["finding"] == event["finding"]] if "entry" not in event else [line]
    instead = next((struck[one] for one in said if one in struck), None)
    if instead is not None:
        raise FactoryError("no_ruling", f"the director struck this from the list of {ticket}: {instead}")
    if event["finding"] not in overruled(record):
        runs.note(ctx, ticket, OVERRULED, event)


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
    rulings = [entry for entry in intent.current(intent.read_entries(ctx))[0] if entry.get("type") in intent.RULINGS]
    return ([entry for entry in rulings if entry.get("text") in struck]
            + [entry for entry in rulings if entry.get("text") not in struck and entry.get("at", "") >= began][::-1])


def filed(record: dict | None, number: int) -> dict | None:
    """The history entry of a finding that blocks, or that nobody has settled yet."""
    from factory_cli import findings  # it imports this module
    return next((record["history"][at] for at, detail in findings.recorded(record or {})
                 if detail["n"] == number and detail["status"] in ("blocking", findings.PROVEN)), None)


def _finding_hint(ctx: Context, ticket: str, session: str, numbers: list[int]) -> str:
    """Repair it, or let another fresh reviewer say that only its test is wrong, or ask the director: in this order."""
    one, named = numbers[0], ", ".join(map(str, numbers))
    hint = (f"Finding {named} still fails{' each' * (len(numbers) > 1)}: repair the fault. Never bend the code to a test: when the fault is gone and "
            "only the test asks for something else (an example that the documentation no longer gives, the opposite of another finding, one way of "
            f"several), start one more fresh factory:reviewer with `finding` {named}, which takes it back or says what is still wrong, and verify again.")
    if project.unattended(ctx):
        return hint
    newer = _since(ctx, filed(runs.load(ctx, ticket), one)["at"])
    said = "; ".join(f"{entry['id']}: {entry['text'][:120]}" for entry in newer[:SHOWN])
    record = "" if newer else "record their words first (factory intent append --type decision <<'TEXT', a line `- <their words>`, then TEXT), then "
    return (f"{hint} What only the director can settle their word decides{f' (the rulings since are {said})' if newer else ', so ask them'}: "
            f"{record}factory retire {ticket} --finding {one} --entry {newer[0]['id'] if len(newer) == 1 else 'ID'} --session {session}, and verify "
            "again; the report lists either.")


def hint(ctx: Context, ticket: str, session: str, evidence: list[dict]) -> str:
    """What to do about a failing frozen example when a ruling of the director may be the reason: the rulings since, and the
    command. For an earlier ticket's example with no ruling since, how one is recorded: the new ask may be what says the
    opposite. Empty for the run's own example with no ruling since, and for any example in an unattended session, which parks. For a
    reviewer's finding that still fails, who else can take it out."""
    if numbers := [int(match[1]) for entry in evidence if entry["result"] == "fail" and (match := _FINDING.match(entry["check"]))]:
        return _finding_hint(ctx, ticket, session, numbers)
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
    with intent.rule_lock(ctx):
        return _retire_example(ctx, ticket, example, entry, session)


def _retire_example(ctx: Context, ticket: str, example: str, entry: str, session: str) -> dict:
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
    entered = filed(record, number)
    if entered is None:
        raise FactoryError("not_found", f"run '{ticket}' has no open finding {number}; factory finding list {ticket} shows what it has")
    ruling = {known["id"]: known for known in _since(ctx, entered["at"])}.get(entry)
    if ruling is None:
        raise FactoryError("no_ruling", f"{entry} is not a principle, decision or preference in force that is newer than finding {number}; "
                           "a finding gives way only to what the director ruled since")
    runs._check_session(ctx, ticket, session)
    take_out(ctx, ticket, {"finding": number, "claim": entered["detail"]["claim"], "entry": entry, "text": ruling["text"]})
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

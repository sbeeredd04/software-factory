"""`factory strike`: the director takes back one line of what a run decided alone (paper 8).

A run's report, its pull request and `factory assumed` number what the run assumed and the limits it adds. That list
stands in for a question only if an answer to it is carried out. strike marks the line on the run, records the rule that
holds instead as a decision, and says where the rework goes: into the run itself while it is open, else into a follow-up
ticket, which takes every line struck before its own run starts. That one begins where the work is: on the run's branch until
the work is merged, whatever is checked out, then from the branch it was merged into. A line struck again has one rule, the
last; what the director ruled in any other way stays. In the lab one reading of the closing
list by somebody who knows the rules, and one rework, took 72 unattended runs from 23 right to 58 (H51).

It is the director's act, so an unattended session is refused. No claim is needed: a finished run has none.
"""

from __future__ import annotations

import argparse

from factory_cli import ask, assume, intent, project, retire, runs, tickets, unmerged
from factory_cli.common import Context, FactoryError, atomic_write, given

FINISHED = ("report", "done", "closed")  # a run here takes no more work; the follow-up does
_TICKET = """---
kind: feature
---

Take back what {of} decided alone.

{lines}

Hold each rule everywhere the change of {of} touches, and look for the same decision in other places: change it there
too, or name the place and why it stays.

lane: fast
"""


def _follow_up(ctx: Context, ticket: str) -> str:
    """The first {ticket}-fix-{k} that has no run yet, so lines struck together are one piece of work."""
    k = 1
    while runs.load(ctx, f"{ticket[:110]}-fix-{k}") is not None:
        k += 1
    return f"{ticket[:110]}-fix-{k}"


def _write_ticket(ctx: Context, record: dict, follow: str) -> None:
    mine = {e["detail"]["text"] for e in record["history"] if e.get("event") == assume.STRUCK and e["detail"].get("ticket") == follow}
    said = "\n".join(f"- It decided: {text.rstrip('.')}. The rule is: {rule.rstrip('.')}."
                     for text, rule in assume.struck(record).items() if text in mine)
    path = tickets.ticket_dir(ctx, follow) / tickets.TICKET_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, _TICKET.format(of=record["ticket"], lines=said))


def _next_step(ctx: Context, record: dict, follow: str | None, session: str) -> str:
    if follow is None:
        ticket, mine = record["ticket"], f"--session {session}"
        where = f"is still open: hold the rule on its branch {record['branch']}, commit, then factory verify {ticket} {mine}"
        if record["phase"] == "parked":  # verify and the rework wait for the answer
            where = (f"is parked, so its question comes first: factory run claim {ticket} {mine}, factory run advance {ticket} ground "
                     f"{mine} --answer \"<the director's answer>\", factory begin {ticket} {mine}. Then it {where}")
        return f"{ticket} {where}"
    return f"factory begin {follow} --session {session}{_where(ctx, record, follow)}"


def _where(ctx: Context, record: dict, follow: str) -> str:
    """What tells begin to start where the work is: the run's branch, and so the same pull request, until the work is merged.
    Then nothing while the tree holds the work, else a branch of its own from the shared one, which begin's own choice of a base
    would miss on any other branch and with a change that no commit has."""
    unmerged.refresh(ctx)  # a pull request merged on the server is merged
    ref = f"refs/heads/{record['branch']}"
    if any(held["ticket"] == record["ticket"] for held in unmerged.held(ctx, follow, ref)):
        return f" --branch {record['branch']}"
    into = unmerged.shared(ctx)
    if not into or unmerged.holds(ctx, "HEAD", unmerged._tip(ctx, ref) or into[1]):
        return ""
    return f" --branch factory/{follow} --base-sha {into[1]}"


def _rule(ctx: Context, record: dict, line: str, instead: str) -> dict:
    """The ruling that holds instead: the one in force with these words, else a new decision. Only what an earlier strike of
    this line wrote goes out of force, and not while another struck line rests on it: whatever else says the same is the
    director's own. An entry is known by its time and words, since its id may be another one on another branch."""
    earlier = [e["detail"] for e in record["history"] if e.get("event") == assume.STRUCK and e["detail"]["text"] == line]
    wrote = {(detail["instead"], detail.get("wrote")) for detail in earlier}
    others = {rule for run in runs.list_runs(ctx) for text, rule in assume.struck(run).items()
              if (run["ticket"], text) != (record["ticket"], line)}
    active = intent.current(intent.read_entries(ctx))[0]
    past = [e for e in active if e["text"] != instead and e["text"] in {detail["instead"] for detail in earlier}]
    gone = [e["id"] for e in past if (e["text"], e.get("at")) in wrote and e["text"] not in others]
    known = [e["id"] for e in active if e["text"] == instead and e.get("type") in retire.RULINGS]
    said = {"supersedes": gone, "stays": [e["id"] for e in past if e["id"] not in gone]}
    if known and not gone:
        return {"entry": known[0], "wrote": None, **said}
    entry = intent.append(ctx, "decision", instead, supersedes=gone)["id"]
    return {"entry": entry, "wrote": next(e["at"] for e in intent.read_entries(ctx) if e["id"] == entry), **said}


def strike(ctx: Context, ticket: str, number: int, instead: str, session: str) -> dict:
    if project.unattended(ctx):
        raise FactoryError("attended_only", "a line is struck by the director, in their own session, not in an unattended one")
    record = runs.load(ctx, runs._check_ticket(ticket))
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    lines = {line["n"]: line["text"] for line in assume.lines(record)}
    if number not in lines:
        listed = "; ".join(f"{n}. {text}" for n, text in lines.items()) or "nothing"
        raise FactoryError("no_such_line", f"{ticket} has no line {number}; it decided alone: {listed}")
    if not instead:
        raise FactoryError("invalid_strike", f"give the rule that holds instead on standard input: factory strike {ticket} "
                           f"{number} --session {session} <<'TEXT', the rule on the next line, then TEXT")
    follow = _follow_up(ctx, ticket) if record["phase"] in FINISHED else None
    rule = _rule(ctx, record, lines[number], instead)
    record = runs.note(ctx, ticket, assume.STRUCK, {"text": lines[number], "instead": instead, "ticket": follow, "wrote": rule.pop("wrote")})
    if follow:
        _write_ticket(ctx, record, follow)
    return {"ticket": ticket, "struck": lines[number], "instead": instead, **rule, "follow_up": follow,
            "next_step": _next_step(ctx, record, follow, session)}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `strike ID N --session S`; the rule that holds instead is read from stdin."""
    parser = sub.add_parser("strike", help="take back one numbered line of what a run decided alone; the rule that holds "
                            "instead, fit to publish, is read from stdin")
    parser.add_argument("ticket")
    parser.add_argument("number", type=int, help="the line's number in the report, the pull request or factory assumed")
    parser.add_argument("--session", required=True, help="this session's id, used in the next command")
    parser.set_defaults(func=lambda args, ctx: strike(ctx, args.ticket, args.number, ask.one_line(given()), args.session))

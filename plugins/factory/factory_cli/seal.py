"""`factory seal`: one call after verify passes.

It records the report. A lane that the kernel merges (ending.merges; approved by the director, 2026-12-13) is done only once
it has landed: seal hands the run to `factory land` (land.py), which merges it into the integration branch, checks the
merged tree and only then marks it done; an unattended run with a remote goes to `factory land --remote` (remote.py)
instead, since unattended landing is remote-only. Every other run seal ends itself, as done with its claim released, or,
with a remote, it leaves the run in integrate and names the command that opens the pull request (ending.py). It does not
push, it does not open a pull request, and it does not call `factory next`; the loop does (AD-16).
"""

from __future__ import annotations

import argparse

from factory_cli import assume, binding, ending, findings, ignored, land, land_approve, runs, say, tier, trailers, unmerged
from factory_cli import remote as land_remote
from factory_cli.common import Context, FactoryError


def loose(ctx: Context) -> list[str]:
    """The paths the tree holds and no commit does, outside .factory/. Byte code that a project does not ignore is no
    work (tier.py)."""
    return [path for path in land._dirty(ctx.project) if not tier._UNCOUNTED.search(path)]


def _require_committed(ctx: Context, record: dict, session: str) -> None:
    """Refuse while the tree holds work no commit does: the report says the work is on the branch. Code that the change
    imports and git ignores is such work too (ignored.py)."""
    left = loose(ctx)
    if left:
        raise FactoryError("uncommitted", ending.pending(left))
    ignored.refuse(ctx, record, session)


def _where(ctx: Context, record: dict, builds_on: list[dict]) -> str:
    """Which branch the work is on, and what else a merge of it brings."""
    if ending.spike(ctx, record["ticket"]):
        tried = unmerged.holds(ctx, str(record["base_sha"]), "HEAD")
        return " A spike ends with its decision." + ("" if tried else f" What it tried is on branch {record['branch']}, not merged.")
    into, done = unmerged.shared(ctx), unmerged.work(ctx, record)
    also = ", ".join(held["ticket"] + (" (given up)" if held.get("given_up") else "") for held in builds_on)
    if into and done and done["merged"]:  # merged between the pass and the seal
        return f" The work is on branch {record['branch']}, and {into[0]} holds it already" + (f"; not merged: {also}" if also else "") + "."
    return (f" The work is on branch {record['branch']}, not merged" + (f" into {into[0]}" if into else "")
            + (f"; that branch also holds {also}, not merged either" if also else "") + ".")


def _report(ctx: Context, record: dict, step: str, remote: bool, lane: bool = False) -> dict:
    into = unmerged.shared(ctx) if step == ending.REMOTE and not lane else None
    untested = "".join(f" No test covers it: {said['text']}." for said in assume.instead_of_a_test(record))
    summary = f"Verified {record['ticket']} at tier {record.get('tier', 'low')}.{untested}" + assume.sentence(record)
    if warning := say.frozen_warning(record):
        summary += f" {warning.capitalize()}."
    builds_on = [] if lane else unmerged.held(ctx, record["ticket"], "HEAD")
    where = "" if lane else _where(ctx, record, builds_on)
    if lane:
        summary += " Worked in a lane, so it lands on the integration branch before done."
    elif step == ending.REMOTE:
        summary += where + " A remote exists, so integrate is still open."
    else:
        summary += where + " No pull request is due; the loop moves on with factory next."
    return {
        "ticket": record["ticket"],
        "verdict": "pass",
        "tier": record.get("tier", "low"),
        "attempts": record.get("attempts", 0),
        "assumptions": assume.texts(record),
        "limits": assume.texts(record, "limits"),
        "limits_missing": assume.missing(record),
        "overturned": assume.texts(record, "overturned"),
        "builds_on": builds_on,
        "head": unmerged._tip(ctx, "HEAD"),  # the commit that passed, whatever is committed on the branch later
        "into": into[0] if into else None,
        "remote": remote,
        "summary": summary,
        "say": say.text(ctx, record, where.strip()),
    }


def _kept(report: dict) -> dict:
    """The report as the run keeps it: the texts made from it are made again when somebody needs them."""
    return {key: value for key, value in report.items() if key not in ("say", "body")}


def seal(ctx: Context, ticket: str, session: str, *, expected: list[str] | None = None) -> dict:
    ticket = runs._check_ticket(ticket)
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    if record["phase"] != "integrate":
        raise FactoryError(
            "wrong_phase",
            f"run '{ticket}' is in {record['phase']}; factory seal runs after verify passes (phase integrate)",
        )
    remote = land_approve.has_remote(ctx)
    if expected is not None and remote:
        raise land.scope_error()
    if remote:
        unmerged.refresh(ctx)
    step = ending.step(ctx, record)
    if expected is not None and step != ending.LAND:
        raise land.scope_error()
    if expected is not None or ending.merges(ctx, record):
        report = _report(ctx, record, step, remote, lane=True)
        if step == ending.REMOTE:  # unattended landing is remote-only
            landing = land_remote.land(ctx, ticket, session, report=_kept(report))
        else:
            landing = land.land(ctx, ticket, session, report=_kept(report), expected=expected)
        if landing["landed"]:
            report["say"] += f"\nMerged into {landing['into']}."
        return {
            "ticket": ticket, "session": session, "sealed": True, "phase": landing["phase"], "remote": remote,
            "integrated": landing["landed"], "pushed": False, "next": None, "next_step": landing["next_step"],
            "report": report, "land": landing,
        }
    unmerged.require_branch(ctx, record)
    binding.check(ctx, record)  # the working tree is the patch the pass verified
    _require_committed(ctx, record, session)
    findings.refuse_open(record)
    assume.refuse_struck(ctx, record)
    report = _report(ctx, record, step, remote)
    report["trailers"] = trailers.lines(ctx, record)
    if step == ending.REMOTE:
        report["body"] = say.body(ctx, record, report["trailers"])
    runs.log_event(ctx, ticket, session, "report", _kept(report))
    if step == ending.SEAL:
        runs.advance(ctx, ticket, "report", session, report["summary"], None)
        record = runs.advance(ctx, ticket, "done", session, "nothing to merge here", None)
        runs.release(ctx, ticket, session)
        phase, next_step = record["phase"], "run factory next"
    else:
        phase, only_here = "integrate", ending.only_here(ctx)
        next_step = ending.advice(ctx, record, session) + (f"; {only_here}" if only_here else "")
    return {
        "ticket": ticket,
        "session": session,
        "sealed": True,
        "phase": phase,
        "remote": remote,
        "integrated": False,
        "pushed": False,
        "next": None,
        "next_step": next_step,
        "report": report,
    }


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    return seal(ctx, args.ticket, args.session, expected=land.expectation(args))


def register(sub: argparse._SubParsersAction) -> None:
    """Add `seal ID --session S`."""
    parser = sub.add_parser(
        "seal",
        help="record the report; in a lane, land it; with no remote, finish without integrate, push or next",
    )
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    land.merge_option(parser)
    parser.set_defaults(func=_handle)

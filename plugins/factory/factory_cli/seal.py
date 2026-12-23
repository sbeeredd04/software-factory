"""`factory seal`: one call after verify passes.

It records the report. In a lane (approved by the director, 2026-12-13) done means landed: seal hands the
run to `factory land` (land.py), which merges it into the integration branch, checks the merged
tree and only then marks it done; an unattended run with a remote goes to `factory land --remote`
(remote.py) instead, since unattended landing is remote-only. That holds where there is an integration branch
(unmerged.lands): the kernel merges nothing into the branch a repository starts from, so without one a lane ends as the
main checkout does. Otherwise, when the project has no git remote, it moves the
run to done and releases the claim. It does not push, it does not open a pull request, and it
does not call `factory next`; the loop does (AD-16). A remote leaves the run in integrate.
"""

from __future__ import annotations

import argparse
import subprocess

from factory_cli import assume, binding, findings, land, land_approve, runs, say, tier, trailers, unmerged
from factory_cli import remote as land_remote
from factory_cli.common import Context, FactoryError


def _has_remote(ctx: Context) -> bool:
    try:
        proc = subprocess.run(
            ["git", "-C", str(ctx.project), "remote"],
            capture_output=True, text=True, check=True,
        )
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "").strip()
        raise FactoryError("git_failed", f"git remote failed: {detail}") from exc
    return bool(proc.stdout.strip())


def loose(ctx: Context) -> list[str]:
    """The paths the tree holds and no commit does, outside .factory/. Byte code that a project does not ignore is no
    work (tier.py)."""
    return [path for path in land._dirty(ctx.project) if not tier._UNCOUNTED.search(path.strip('"'))]


def _require_committed(ctx: Context, record: dict) -> None:
    """Refuse while the tree holds work no commit does: the report says the work is on the branch."""
    left = loose(ctx)
    if left:
        raise FactoryError("uncommitted", f"the verified change is not all in the commits of {record['branch']}; uncommitted: "
                           f"{', '.join(left[:5])}. Commit it there, then factory seal {record['ticket']} again. A file that "
                           "is no part of the change must be out of the tree, or ignored by git, when verify runs")


def _where(ctx: Context, record: dict, builds_on: list[dict]) -> str:
    """Which branch the work is on, and what else a merge of it brings."""
    into = unmerged.shared(ctx)
    also = ", ".join(held["ticket"] for held in builds_on)
    return (f" The work is on branch {record['branch']}, not merged" + (f" into {into[0]}" if into else "")
            + (f"; that branch also holds {also}, not merged either" if also else "") + ".")


def _report(ctx: Context, record: dict, remote: bool, lane: bool = False) -> dict:
    into = unmerged.shared(ctx)
    untested = "".join(f" No test covers it: {said['text']}." for said in assume.instead_of_a_test(record))
    summary = f"Verified {record['ticket']} at tier {record.get('tier', 'low')}.{untested}" + assume.sentence(record)
    builds_on = [] if lane else unmerged.held(ctx, record["ticket"], "HEAD")
    if lane:
        summary += " Worked in a lane, so it lands on the integration branch before done."
    elif remote:
        summary += _where(ctx, record, builds_on) + " A remote exists, so integrate is still open."
    else:
        summary += _where(ctx, record, builds_on) + " No remote, so no pull request; the loop moves on with factory next."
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
        "into": into[0] if into and remote and not lane else None,
        "remote": remote,
        "summary": summary,
        "say": say.text(ctx, record, "" if lane else _where(ctx, record, builds_on).strip()),
    }


def _kept(report: dict) -> dict:
    """The report as the run keeps it: the texts made from it are made again when somebody needs them."""
    return {key: value for key, value in report.items() if key not in ("say", "body")}


def seal(ctx: Context, ticket: str, session: str) -> dict:
    ticket = runs._check_ticket(ticket)
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    if record["phase"] != "integrate":
        raise FactoryError(
            "wrong_phase",
            f"run '{ticket}' is in {record['phase']}; factory seal runs after verify passes (phase integrate)",
        )
    remote = _has_remote(ctx)
    if remote:
        unmerged.refresh(ctx)
    if runs.lane_run(ctx, record) and unmerged.lands(ctx):
        report = _report(ctx, record, remote, lane=True)
        if remote and land_approve.remote_only(ctx, ticket):  # unattended landing is remote-only
            runs.log_event(ctx, ticket, session, "report", _kept(report))
            landing = land_remote.land(ctx, ticket, session)
        else:
            landing = land.land(ctx, ticket, session, report=_kept(report))
        if landing["landed"]:
            report["say"] += f"\nMerged into {landing['into']}."
        return {
            "ticket": ticket, "session": session, "sealed": True, "phase": landing["phase"], "remote": remote,
            "integrated": landing["landed"], "pushed": False, "next": None, "report": report, "land": landing,
        }
    unmerged.require_branch(ctx, record)
    binding.check(ctx.project, record)  # the working tree is the patch the pass verified
    _require_committed(ctx, record)
    findings.refuse_open(record)
    assume.refuse_struck(record)
    report = _report(ctx, record, remote)
    report["trailers"] = trailers.lines(ctx, record)
    if remote:
        report["body"] = say.body(ctx, record, report["trailers"])
    runs.log_event(ctx, ticket, session, "report", _kept(report))
    phase = "integrate"
    if not remote:
        runs.advance(ctx, ticket, "report", session, report["summary"], None)
        record = runs.advance(ctx, ticket, "done", session, "no remote", None)
        runs.release(ctx, ticket, session)
        phase = record["phase"]
    return {
        "ticket": ticket,
        "session": session,
        "sealed": True,
        "phase": phase,
        "remote": remote,
        "integrated": False,
        "pushed": False,
        "next": None,
        "report": report,
    }


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    return seal(ctx, args.ticket, args.session)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `seal ID --session S`."""
    parser = sub.add_parser(
        "seal",
        help="record the report; in a lane, land it; with no remote, finish without integrate, push or next",
    )
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.set_defaults(func=_handle)

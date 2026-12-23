"""Review findings that block only when the kernel reproduces them (pending director sign-off).

A model reviewer's finding counts only when it comes from a fresh session, one that never held
the run's claim, and names a command whose rerun by the kernel fails on the change. The kernel
then runs it on the fair base: a failure there too is pre-existing and does not block. Every
finding is recorded as a `finding` event; one that does not reproduce is logged, not blocking.

Findings are filed at integrate, after a pass. A blocking one moves the run back to build without spending an attempt. Verify
reruns each blocking finding as a `finding N` item, so the run passes again only once the
command passes on the change, and land refuses a blocking finding newer than the last pass.
"Fresh" is the session id the reviewer gives; the kernel cannot see who wrote the patch.
"""

from __future__ import annotations

import argparse

from factory_cli import facts, fair_base, leftovers, override_checks, planted, profile, runs, unmerged
from factory_cli.common import Context, FactoryError
from factory_cli.verify_shell import clip, item, run_shell

PREFIX = "finding "


def authors(record: dict) -> set[str]:
    """Every session that ever held the run's claim, from the claim events and the live claim."""
    found = {(entry.get("detail") or {}).get("session") for entry in record.get("history") or []
             if entry.get("event") in ("claimed", "renewed", "taken_over") and isinstance(entry.get("detail"), dict)}
    found.add((record.get("claim") or {}).get("session"))
    return {session for session in found if session}


def recorded(record: dict) -> list[tuple[int, dict]]:
    return [(index, entry["detail"]) for index, entry in enumerate(record.get("history") or [])
            if entry.get("event") == "finding" and isinstance(entry.get("detail"), dict)]


def _reproduced(out: dict) -> bool:
    return (out["result"] == "fail" and out.get("code") not in (126, 127)
            and not planted._INVALID.search(out.get("output", "") or ""))


def add(ctx: Context, ticket: str, session: str, command: str, claim: str, timeout: int | None) -> dict:
    from factory_cli.verify_run import _Base, _timeout  # verify_run imports this module
    record = runs.load(ctx, runs._check_ticket(ticket))
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    if record["phase"] != "integrate":  # the base window below must not race the author's edits or verify
        raise FactoryError("wrong_phase", f"run '{ticket}' is in {record['phase']}; findings are filed after verify passes (integrate)")
    if session in authors(record):
        raise FactoryError("not_fresh", f"session '{session}' held the claim on '{ticket}'; a finding must come "
                           "from a fresh reviewer that did not write the patch")
    override_checks.check_command(command)
    if not facts.recognised(command) and command not in profile._configured_checks(ctx):
        raise FactoryError("unrecognised_command", f"{command!r} is not a recognised runner call and not a recorded check")
    limit = _timeout(ctx, timeout)
    fair_base.recover(ctx)  # a killed base run left the old code in the tree
    status, base_detail = "unreproduced", ""
    with leftovers.quietly(ctx):  # the pass is bound to the tree, and the reviewer's command writes there as any test does
        head = run_shell(command, ctx.project, limit)
        if _reproduced(head):
            on_base = _Base(ctx, ticket, unmerged.own_start(ctx, record)).run(command, limit)
            status = "pre-existing" if _reproduced(on_base) else "blocking"
            base_detail = clip(on_base.get("output", "") or on_base.get("detail", ""))
    detail = {"n": len(recorded(record)) + 1, "session": session, "command": command, "claim": claim.strip(),
              "status": status, "change": clip(head.get("output", "") or head.get("detail", "")), "base": base_detail}
    with runs._open_record(ctx, ticket) as live:
        if status == "blocking":
            runs._move(live, "build", "finding", detail, None)  # no attempt spent: the verdict was wrong
        else:
            runs._event(live, "finding", detail)
        saved = runs._save(ctx, live)
    return {"ticket": ticket, "phase": saved["phase"], "finding": detail}


def evidence(ctx: Context, record: dict, timeout: int) -> list[dict]:
    """Verify items rerunning every blocking finding on the change."""
    items = []
    for _index, detail in recorded(record):
        if detail.get("status") != "blocking":
            continue
        out = run_shell(detail["command"], ctx.project, timeout)
        result = "pass" if out["result"] == "pass" else ("fail" if _reproduced(out) else "inconclusive")
        items.append(item(f"{PREFIX}{detail['n']}", detail["command"], result,
                          f"{detail['claim'][:120]}: " + clip(out.get("output", "") or out.get("detail", ""))))
    return items


def refuse_open(record: dict) -> None:
    """Refuse when a blocking finding was recorded after the latest pass verdict."""
    index = runs._last_pass(record.get("history") or [])
    late = [detail["n"] for at, detail in recorded(record) if at > index and detail.get("status") == "blocking"]
    if late:
        raise FactoryError("open_finding", f"finding {', '.join(map(str, late))} reproduced after the last pass; "
                           f"fix it and run factory verify {record.get('ticket')} again")


def _add(args: argparse.Namespace, ctx: Context) -> dict:
    return add(ctx, args.ticket, args.session, args.command, args.claim, args.timeout)


def _list(args: argparse.Namespace, ctx: Context) -> dict:
    record = runs.load(ctx, runs._check_ticket(args.ticket))
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{args.ticket}'")
    return {"ticket": args.ticket, "findings": [detail for _index, detail in recorded(record)]}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `finding add` and `finding list` (pending director sign-off)."""
    parser = sub.add_parser("finding", help="record a reviewer finding; it blocks only if its command reproduces")
    verbs = parser.add_subparsers(dest="verb", required=True)
    add_cmd = verbs.add_parser("add", help="rerun a fresh reviewer's command and record the finding")
    add_cmd.add_argument("ticket", help="ticket id")
    add_cmd.add_argument("--session", required=True, help="the reviewer's session id; never the run's claimant")
    add_cmd.add_argument("--command", required=True, help="a command that fails on the change if the finding holds")
    add_cmd.add_argument("--claim", required=True, help="what the reviewer says is wrong, one line")
    add_cmd.add_argument("--timeout", type=int, help="seconds for the command; default checks.timeout_seconds")
    add_cmd.set_defaults(func=_add)
    list_cmd = verbs.add_parser("list", help="the findings recorded on a run")
    list_cmd.add_argument("ticket", help="ticket id")
    list_cmd.set_defaults(func=_list)

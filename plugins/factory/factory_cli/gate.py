"""Completion gate (verification spec, slice 1): `factory gate ID` and the Stop hook.

`factory gate ID` checks one ticket against the tree as it is now: the examples still
match examples.lock, every pytest accept-*/reject-* case passes, and every command in
checks.test, checks.lint and checks.types exits 0. It prints the items and `ok`; it never
changes state. Cases the gate cannot run are listed as unchecked, and fail the gate only
when gate.unchecked_cases is "block".

`factory gate --hook` is the Stop hook. It reads the hook event on stdin and stays silent
unless the event's session_id holds an unexpired claim on a run in build, verify,
integrate or report. For such a run it runs the gate; on failure it prints
{"decision": "block", "reason": ...} so Claude keeps working, and logs a `gate` event in
the run history. After gate.max_blocks blocks in a row for one run it lets the session
end and says why. Any internal fault stays silent, like the guard.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from factory_cli import cases, claims, config, runs, tickets
from factory_cli.common import Context, FactoryError
from factory_cli.settings import check_commands

CHECK_KEYS = ("test", "lint", "types")
ACTIVE_PHASES = ("build", "verify", "integrate", "report")
OK_RESULTS = ("pass", "skipped")
_REASON_ITEMS = 5
_FAULTS = (FactoryError, OSError, ValueError, TypeError, KeyError, AttributeError, IndexError)


def _lock_item(ctx: Context, ticket: str) -> dict[str, Any]:
    item = {"check": "verify-lock", "command": f"factory verify-lock {ticket}", "result": "fail", "detail": ""}
    try:
        result = tickets.verify(ctx, ticket)
    except FactoryError as exc:
        item["detail"] = exc.message
        return item
    if result["ok"]:
        item.update(result="pass", detail="examples match examples.lock")
    else:
        item["detail"] = ", ".join(f"{m['path']} {m['reason']}" for m in result["mismatches"])
    return item


def evaluate(ctx: Context, ticket: str) -> dict[str, Any]:
    """Run the gate for one ticket. Never writes state."""
    if not tickets.ticket_dir(ctx, ticket).is_dir():
        raise FactoryError("not_found", f"ticket {ticket} has no directory under .factory/tickets/")
    cfg = config.load(ctx)
    gate_cfg = cfg.get("gate", {})
    timeout = int(gate_cfg.get("timeout_seconds", 300))
    block_unchecked = gate_cfg.get("unchecked_cases", "report") == "block"
    items = [_lock_item(ctx, ticket)]
    for path in cases.case_files(tickets.ticket_dir(ctx, ticket) / tickets.EXAMPLES):
        items.append(cases.run_case(ctx, path, timeout))
    checks = cfg.get("checks", {})
    for key in CHECK_KEYS:
        commands = check_commands(checks, key)
        if not commands:
            items.append({"check": key, "command": "", "result": "skipped",
                          "detail": f"no checks.{key} command is configured"})
        items.extend(cases.run_check(ctx, key, command, timeout) for command in commands)
    allowed = OK_RESULTS if block_unchecked else (*OK_RESULTS, "unchecked")
    failing = [item for item in items if item["result"] not in allowed]
    record = runs.load(ctx, ticket)
    return {
        "ticket": ticket,
        "phase": record.get("phase") if record else None,
        "ok": not failing,
        "items": items,
        "failing": [item["check"] for item in failing],
        "unchecked": [item["check"] for item in items if item["result"] == "unchecked"],
    }


def _blocks_in_a_row(record: dict) -> int:
    count = 0
    for entry in reversed(record.get("history") or []):
        detail = entry.get("detail") if isinstance(entry.get("detail"), dict) else {}
        if entry.get("event") != "gate" or not detail.get("blocked"):
            break
        count += 1
    return count


def _claimed_runs(ctx: Context, session: str) -> list[dict]:
    """Runs in an active phase whose unexpired claim belongs to session."""
    found = []
    for record in runs.list_runs(ctx):
        ticket = record.get("ticket")
        if not isinstance(ticket, str) or record.get("phase") not in ACTIVE_PHASES:
            continue
        claim = claims.read_lock(runs.runs_dir(ctx), ticket)
        if claim and claim.get("session") == session and not claims.expired(claim):
            found.append(record)
    return found


def _reason(result: dict[str, Any], ticket: str, phase: str) -> str:
    failing = [item for item in result["items"] if item["check"] in result["failing"]]
    lines = [f"- {item['check']}: {item['result']}, {item['detail']}" for item in failing[:_REASON_ITEMS]]
    if len(failing) > _REASON_ITEMS:
        lines.append(f"- and {len(failing) - _REASON_ITEMS} more; run `factory gate {ticket}` for all")
    return (f"Factory gate: run {ticket} is in {phase} and its checks do not pass yet.\n"
            + "\n".join(lines)
            + f"\nFix what fails and stop again; `factory gate {ticket}` shows the same checks. "
            "If you cannot fix it, park the run with one question where the phase allows it, "
            "and say in your report what still fails.")


def hook(ctx: Context, event: dict[str, Any]) -> dict[str, Any] | None:
    """The Stop hook decision, or None to let the session end silently."""
    session = event.get("session_id")
    if not isinstance(session, str) or not session or not runs.runs_dir(ctx).is_dir():
        return None
    max_blocks = int(config.load(ctx).get("gate", {}).get("max_blocks", 3))
    reasons: list[str] = []
    released: list[str] = []
    for record in _claimed_runs(ctx, session):
        ticket, phase = record["ticket"], record["phase"]
        result = evaluate(ctx, ticket)
        if result["ok"]:
            continue
        if _blocks_in_a_row(record) >= max_blocks:
            runs.log_event(ctx, ticket, "gate", {"blocked": False, "released": True, "failing": result["failing"]})
            released.append(f"Factory gate: run {ticket} still fails {', '.join(result['failing'])} after "
                            f"{max_blocks} blocked stops; letting the session end. The run is not done.")
            continue
        runs.log_event(ctx, ticket, "gate", {"blocked": True, "failing": result["failing"]})
        reasons.append(_reason(result, ticket, phase))
    if reasons:
        return {"decision": "block", "reason": "\n\n".join(reasons)}
    if released:
        return {"systemMessage": "\n".join(released)}
    return None


def _cmd_gate(args: argparse.Namespace, ctx: Context) -> dict[str, Any] | None:
    if not args.hook:
        if not args.ticket:
            raise FactoryError("usage", "give a ticket id, or --hook to read a Stop event on stdin")
        return evaluate(ctx, tickets.validate_id(args.ticket))
    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
        return hook(ctx, event) if isinstance(event, dict) else None
    except _FAULTS as exc:
        sys.stderr.write(f"factory gate: internal error, staying silent: {exc}\n")
        return None


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("gate", help="run a ticket's frozen cases and checks; --hook is the Stop hook")
    parser.add_argument("ticket", nargs="?", help="ticket id (not used with --hook)")
    parser.add_argument("--hook", action="store_true", help="read a Stop hook event on stdin; block or stay silent")
    parser.set_defaults(func=_cmd_gate)

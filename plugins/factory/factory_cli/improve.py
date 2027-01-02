"""Evidence and project lesson review for /factory:improve (AD-16)."""

from __future__ import annotations

import argparse
import re
import shlex
from collections import defaultdict

from factory_cli import intent, runs, tickets
from factory_cli.common import Context, FactoryError

# Evidence can contain arbitrary prose and commands. Only project check identifiers
# and the kernel's named feature, principle and regression checks belong here.
_CHECK = re.compile(r"(?:feature |principle |regress )?[A-Za-z0-9][A-Za-z0-9_.:-]*(?:/[A-Za-z0-9][A-Za-z0-9_.-]*)*")
_STATUSES = {*runs.VERDICTS, "failed", "passed", "error", "inconclusive", "skipped", "unknown", "none", "ok"}


_FOLLOW_UP = {
    "still_failing": "failed again",
    "later_pass": "passed on retest",
    "unknown": "has no conclusive retest in the latest attempt",
}

_Commands = frozenset[str | None]


def _check_results(detail: dict, wanted: set[str] | None) -> dict[str, set[tuple[str | None, str]]]:
    """Keep command identities private. A label can cover several commands."""
    results = defaultdict(set)
    rows = detail.get("evidence")
    if not isinstance(rows, list):
        return results
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("check")
        if not isinstance(name, str) or (wanted is not None and name not in wanted):
            continue
        if len(name) > 256 or name.lower() in _STATUSES or not _CHECK.fullmatch(name):
            continue
        # The verifier emits "" for commandless checks. Malformed values can
        # establish that a failure was recorded, but can never identify a retest.
        command = row.get("command", "")
        if not isinstance(command, str) or (command and not command.strip()) or re.search(r"[\x00\ud800-\udfff]", command):
            command = None
        value = row.get("result")
        results[name].add((command, value if value in ("fail", "pass") else "unknown"))
    return results


def _passed(results: set[tuple[str | None, str]]) -> bool:
    return bool(results) and all(command is not None and result == "pass" for command, result in results)


def _outcomes(record: dict, commands: dict[str, _Commands] | None = None,
              wanted: set[str] | None = None) -> dict[str, str]:
    """Classify checks by ticket. A later pass of the run alone proves nothing about a check."""
    history = record.get("history", [])
    if not isinstance(history, list):
        raise FactoryError("corrupt_json", "Invalid run history. Inspect the run records before comparing them.")
    first_failure = defaultdict(dict)
    ever_failed = set()
    latest, outcome, checks = -1, None, {}
    for index, event in enumerate(history):
        if not isinstance(event, dict) or event.get("event") not in ("verdict", "rerun"):
            continue
        latest = index
        detail = event.get("detail")
        if not isinstance(detail, dict):
            detail = {}
        outcome = detail.get("verdict") if event["event"] == "verdict" else None
        checks = _check_results(detail, wanted)
        for name, results in checks.items():
            for command, result in results:
                if result == "fail":
                    ever_failed.add(name)
                    if outcome == "fail":
                        first_failure[name].setdefault(command, index)
    statuses = {}
    for name, failures in first_failure.items():
        results = checks.get(name, set())
        # Retest every failed command before claiming recovery. One repeated
        # failure is enough to show that a previously failing command still fails.
        if outcome in ("pass", "fail") and _passed(results) and failures.keys() <= {cmd for cmd, _ in results}:
            statuses[name] = "later_pass"
        elif outcome == "fail" and any(cmd is not None and result == "fail" and failures[cmd] < latest
                                       for cmd, result in results):
            statuses[name] = "still_failing"
        else:
            statuses[name] = "unknown"
    if outcome == "pass":
        for name, results in checks.items():
            if name not in ever_failed and _passed(results):
                statuses[name] = "pass_only"
    if commands is not None:
        for name, status in statuses.items():
            commands[name] = (frozenset(cmd for cmd, _ in checks[name]) if status == "pass_only"
                              else frozenset(first_failure[name]))
    return statuses


def _comparison(examples: list[str], passing: list[str], commands: dict[str, _Commands]) -> str | None:
    """Match all commands that failed in the displayed pair. Never publish their text."""
    required = frozenset().union(*(commands[ticket] for ticket in examples))
    if None in required or ("" in required and len(required) > 1):
        return None
    # A commandless check can only be compared by label, with another commandless check.
    candidates = (ticket for ticket in passing if required <= commands[ticket] and
                  ("" not in commands[ticket] or required == commands[ticket]))
    return min(candidates, key=lambda ticket: (len(commands[ticket]), ticket), default=None)


def _focused_pair(focus: str, open_cases: list[str], recovered: list[str], passing: list[str],
                  commands: dict[str, _Commands]) -> tuple[list[str], str | None]:
    # Keep an open failure in the pair. Prefer a contrasting outcome when both can be compared.
    pool = recovered + open_cases if focus in open_cases else open_cases or recovered
    peers = [ticket for ticket in pool if ticket != focus]
    first = [focus, peers[0]]
    match = _comparison(first, passing, commands)
    if match or not open_cases or not passing or len(peers) == 1:
        return first, match

    # Index only passes covering the focus. Start with the rarest required command,
    # then check the whole pair against a single pass, never a union of passes.
    by_command = defaultdict(list)
    for ticket in passing:
        if commands[focus] <= commands[ticket]:
            for command in commands[ticket]:
                by_command[command].append(ticket)
    tried = {commands[peers[0]]}
    for peer in peers[1:]:
        signature = commands[peer]
        if signature in tried:
            continue
        tried.add(signature)
        candidates = min((by_command.get(cmd, []) for cmd in signature), key=len)
        if candidates and (match := _comparison([focus, peer], candidates, commands)):
            return [focus, peer], match
    return first, None


def _evidence(statuses: dict[str, str], commands: dict[str, _Commands], focus: str | None = None,
              *, brief: bool = False) -> dict:
    groups = defaultdict(list)
    for ticket in sorted(statuses):
        groups[statuses[ticket]].append(ticket)
    open_cases = groups["still_failing"] + groups["unknown"]
    recovered = groups["later_pass"]
    if brief and focus is None and open_cases and groups["pass_only"]:
        focus = open_cases[0]  # Keep the first open failure while looking for a comparable peer.
    if focus is None:
        examples = (open_cases[:1] + recovered + open_cases[1:])[:2]
        comparison = _comparison(examples, groups["pass_only"], commands)
    else:
        examples, comparison = _focused_pair(focus, open_cases, recovered, groups["pass_only"], commands)
    return {
        "failed_tickets": len(open_cases) + len(recovered),
        **{key: len(groups[key]) for key in ("later_pass", "still_failing", "unknown", "pass_only")},
        "examples": examples, "comparison": comparison, "cost": None,
    }


def report(ctx: Context, *, brief: bool = False, ticket: str | None = None,
           check: str | None = None, records: list[dict] | None = None,
           failed_now: set[str] | None = None) -> dict:
    if records is None:
        records = runs.list_runs(ctx)
    wanted = {check} if check is not None else failed_now
    focused = {}
    if ticket is not None and wanted is None:
        # Only these labels can recur on the named ticket. Still validate all records in order below.
        wanted = set()
        for index, record in enumerate(records):
            if isinstance(record, dict) and record.get("ticket") == ticket and isinstance(record.get("history"), list):
                commands = {}
                statuses = _outcomes(record, commands)
                # Duplicate ticket IDs can have different outcomes and command signatures.
                focused[index] = statuses, commands
                wanted.update(name for name, status in statuses.items() if status != "pass_only")
    by_check, signatures = defaultdict(dict), defaultdict(dict)
    for index, record in enumerate(records):
        run_ticket = record.get("ticket") if isinstance(record, dict) else None
        if not isinstance(run_ticket, str) or not tickets._valid_id(run_ticket):
            raise FactoryError("corrupt_json", "Invalid run ticket ID. Inspect the run records before comparing them.")
        if index in focused:
            statuses, commands = focused[index]
        else:
            commands = {}
            statuses = _outcomes(record, commands, wanted)
        for name, status in statuses.items():
            if wanted is not None and name not in wanted:
                continue
            prior = by_check[name].get(run_ticket)
            by_check[name][run_ticket] = status if prior in (None, status) else "unknown"
            seen = signatures[name].get(run_ticket)
            if prior is None or (prior == status and seen == commands[name]):
                signatures[name][run_ticket] = commands[name]
            else:
                signatures[name][run_ticket] = frozenset({None})
    active, _ = intent.current(intent.read_entries(ctx))
    lessons = [e["id"] for e in active if e.get("type") == "lesson" and re.fullmatch(r"I[0-9]+", e["id"])]
    repeats = []
    for name, statuses in by_check.items():
        if failed_now is not None and name not in failed_now:
            continue
        ids = sorted(key for key, status in statuses.items() if status != "pass_only")
        if len(ids) >= 2 and (ticket is None or ticket in ids) and (check is None or name == check):
            repeats.append({"check": name, "run_count": len(ids), "tickets": ids})
    repeats.sort(key=lambda row: (-row["run_count"], row["check"]))
    advice, prepared = {}, {}
    if brief and active:
        from factory_cli import improvement_proposal

        eligible = {row["check"] for row in repeats}

        def failed(name: str) -> _Commands | None:
            if name not in eligible:
                return None
            if ticket:
                return signatures[name][ticket]
            lead = prepared[name] = _evidence(by_check[name], signatures[name], brief=True)
            return signatures[name][lead["examples"][0]]

        advice = improvement_proposal.investigation_advice(active, failed)
    if brief:
        # Only break ties in unresolved counts. Advice cannot qualify a check for a trial.
        repeats.sort(key=lambda row: row["check"] not in advice)
        repeats.sort(key=lambda row: -sum(s in ("still_failing", "unknown")
                                          for s in by_check[row["check"]].values()))
        if ticket is not None:
            # A check can still fail on other tickets after a successful retest here.
            repeats.sort(key=lambda row: by_check[row["check"]][ticket] == "later_pass")
    # Prefer comparisons with an open case, keeping the focused order in each group.
    leads, fallback = [], []
    for row in repeats:
        name = row["check"]
        evidence = prepared.get(name) or _evidence(by_check[name], signatures[name], ticket, brief=brief)
        if ticket is None or (evidence["comparison"] and (evidence["unknown"] or evidence["still_failing"])):
            leads.append((name, evidence))
            if len(leads) == 3:
                break
        elif len(fallback) < 3:
            fallback.append((name, evidence))
    summary = ({"active_lesson_count": len(lessons), "repeated_check_count": len(repeats)}
               if brief else {"active_lesson_ids": lessons, "repeated_checks": repeats})
    return {
        "read_only": True, "runs_examined": len(records), "skill": "/factory:improve", **summary,
        "recommendations": [
            {"check": name, "evidence": evidence,
             **({"advice": advice[name]} if name in advice else {}),
             "investigation": (f"On {ticket}, this check {_FOLLOW_UP[by_check[name][ticket]]}. Compare the recorded failures."
                               if brief and ticket is not None else
                               "Compare the failing cases and later verdicts across these tickets. "
                               "Did the same condition fail each time?")}
            for name, evidence in (leads + fallback)[:3]
        ],
    }


def on_failure(ctx: Context, ticket: str, evidence: list[dict] | None, *,
               records: list[dict] | None = None) -> dict | None:
    """Offer a comparison only for this failure. A repeat must not block recovery."""
    if not isinstance(evidence, list):
        return None
    failed = {row["check"] for row in evidence if isinstance(row, dict) and row.get("result") == "fail"
              and isinstance(row.get("check"), str)}
    if not failed:
        return None
    try:
        brief = report(ctx, brief=True, ticket=ticket, failed_now=failed, records=records)
    except (FactoryError, OSError):
        return None
    for lead in brief["recommendations"]:
        facts = lead["evidence"]
        if facts["comparison"] and (facts["still_failing"] or facts["unknown"]):
            return {"check": lead["check"], "examples": facts["examples"], "comparison": facts["comparison"],
                    "action": f"sstack improve --brief --ticket {ticket} --check {shlex.quote(lead['check'])}"}
    return None


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    if args.if_effect is not None and args.revoke is None:
        raise FactoryError("usage", "improve --if-effect requires --revoke")
    if args.check is not None and (not args.brief or not _CHECK.fullmatch(args.check)):
        raise FactoryError("usage", "improve --check needs --brief and a check label")
    if args.ticket is not None:
        if not args.brief:
            raise FactoryError("usage", "improve --ticket requires --brief")
        tickets.validate_id(args.ticket)
    if args.review or args.propose or args.approve is not None or args.revoke is not None:
        from factory_cli import improvement_proposal

        if args.review:
            return improvement_proposal.review(ctx)
        return improvement_proposal.command(args, ctx)
    if args.trial:
        from factory_cli import improvement_trial

        return improvement_trial.evaluate_stdin()
    return report(ctx, brief=args.brief, ticket=args.ticket, check=args.check)


def register(sub: argparse._SubParsersAction) -> None:
    class Once(argparse.Action):
        def __call__(self, parser, namespace, values, option_string=None):
            if getattr(namespace, self.dest, None) is not None or not values.strip():
                raise argparse.ArgumentError(self, "supply one non-empty value")
            setattr(namespace, self.dest, values)

    parser = sub.add_parser("improve", allow_abbrev=False, help="inspect recurring checks and review project lessons")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--brief", action="store_true", help="summarize up to three leads with example tickets")
    mode.add_argument("--trial", action="store_true", help="evaluate the JSON comparison supplied on standard input")
    parser.add_argument("--ticket", metavar="ID", help="with --brief, only show repeated checks this ticket failed")
    parser.add_argument("--check", metavar="LABEL", help="with --brief, focus on this exact check")
    mode.add_argument("--review", action="store_true", help="inspect active advice and preview each withdrawal")
    mode.add_argument("--propose", action="store_true", help="preview an advisory project lesson from JSON on stdin")
    mode.add_argument("--approve", action=Once, metavar="DIGEST", help="record the reviewed lesson from the same JSON")
    mode.add_argument("--revoke", action=Once, metavar="DIGEST", help="withdraw a project lesson")
    parser.add_argument("--if-effect", action=Once, metavar="TOKEN", help="with --revoke, require the effect from --review")
    parser.add_argument("--session", action=Once, help="session confirming the decision")
    parser.set_defaults(func=_command)

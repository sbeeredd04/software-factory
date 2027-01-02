"""Review one project-local lesson against an observed failure pair and a named trial."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Callable

from factory_cli import improve, improvement_trial, intent, project, runs
from factory_cli.common import Context, FactoryError, given, local_branch_file, parse_time

_SCOPES = ("workflow", "improve")
WORKFLOW_LIMIT = 3
_IMPACT = "Saving or withdrawing this lesson changes project intent. Open high-risk plans may need fresh approval."


def _digest(data: object) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _line(text: object) -> bool:
    return isinstance(text, str) and 0 < len(text) <= 500 and text == text.strip() and text.isprintable()


def _binding(meta: dict, text: str) -> str:
    values = [meta["basis"], meta["scope"], meta["check"], text]
    if "command_set" in meta:
        values.append(meta["command_set"])
    return _digest(values)


def _lesson(entry: dict, scope: str) -> dict | None:
    """Only structured approvals can activate. Ordinary intent text can contain the same words."""
    meta = entry.get("adaptation")
    if not (isinstance(meta, dict) and scope in _SCOPES and meta.get("scope") == scope
            and entry.get("type") == "lesson" and entry.get("source") == "developer"
            and entry.get("status") == "active" and re.fullmatch(r"I[0-9]+", entry["id"])):
        return None
    check, text, basis = meta.get("check"), entry.get("text"), meta.get("basis")
    if "command_set" in meta and (scope != "improve" or not isinstance(meta["command_set"], str)
                                  or not re.fullmatch("[0-9a-f]{64}", meta["command_set"])):
        return None
    prefix = f"[{scope}/{check}] "
    if not (isinstance(basis, str) and re.fullmatch("[a-f0-9]{64}", basis)
            and isinstance(check, str) and improve._CHECK.fullmatch(check)
            and isinstance(text, str) and text.startswith(prefix) and _line(text[len(prefix):])
            and meta.get("digest") == _binding(meta, text)):
        return None
    return {"id": entry["id"], "check": check, "lesson": text[len(prefix):]}


def lessons(live: list[dict], scope: str) -> list[dict]:
    return [lesson for entry in live if (lesson := _lesson(entry, scope))]


def investigation_advice(live: list[dict], failed: Callable[[str], improve._Commands | None]) -> dict[str, dict]:
    """Check the current slot only. A mismatch must not resurrect an older lesson."""
    latest = {lesson["check"]: (lesson, e["adaptation"]) for e in live if (lesson := _lesson(e, "improve"))}
    advice = {}
    for check, (lesson, meta) in latest.items():
        commands = failed(check)
        if commands and None not in commands and meta.get("command_set") == _digest([meta["basis"], sorted(commands)]):
            advice[check] = lesson
    return advice


def active(ctx: Context, scope: str) -> list[dict]:
    """Current advisory lessons only. Reading them never reads runs or triggers another report."""
    live, _ = intent.current(intent.read_entries(ctx))
    return lessons(live, scope)


def _approved_at(entry: dict) -> str | None:
    """Keep the recorded UTC time across branch moves, even when the lesson ID changes."""
    stamp = entry.get("at")
    if not isinstance(stamp, str) or not stamp.endswith("Z"):
        return None
    try:
        return stamp if parse_time(stamp).tzinfo else None
    except ValueError:
        return None


def _withdrawal_text(digest: str) -> str:
    return f"Revoked improvement {digest}."


def _withdrawals(entries: list[dict]) -> set[str]:
    """A carried withdrawal can lack an ID for an approval absent on the target."""
    approvals, withdrawn = {}, set()
    for entry in entries:
        if "adaptation" in entry:
            if not any(_lesson(entry, scope) for scope in _SCOPES):
                return set()
            approvals[entry["adaptation"]["digest"]] = entry["id"]
        digest = entry.get("revokes")
        if (digest and entry.get("type") == "note" and entry.get("source") == "developer"
                and entry.get("status") == "active" and entry.get("text") == _withdrawal_text(digest)
                and entry.get("supersedes") == ([approvals[digest]] if digest in approvals else [])):
            withdrawn.add(digest)
    return withdrawn


def _target_withdrawals(ctx: Context) -> set[str]:
    """An unreadable target leaves the local review unchanged."""
    from factory_cli import setup_commit, unmerged

    try:
        branch, tip = unmerged.into(ctx, setup_commit.branches(ctx, known=[]))
        if not tip:
            return set()
        root = ctx.home or ctx.project
        path = intent.log_path(ctx)
        source = local_branch_file(root, branch, path.relative_to(root).as_posix(), 1024 * 1024)
        if source and source[0] == tip:
            return _withdrawals(intent.validated_entries(source[1], path) or [])
    except (FactoryError, OSError, ValueError, TypeError, LookupError, AttributeError, RecursionError):
        pass
    return set()


def _review_rows(live: list[dict]) -> list[tuple[str, dict]]:
    """Use the same local advice window for the preview and the guarded write."""
    rows, groups, unbound = [], {}, set()
    for entry in live:
        for scope in _SCOPES:
            lesson = _lesson(entry, scope)
            if lesson is None:
                continue
            digest = entry["adaptation"]["digest"]
            row = {**lesson, "scope": scope, "approved_at": _approved_at(entry),
                   "eligible": False, "resurfaces": None, "rollback": f"sstack improve --revoke {digest}"}
            rows.append((digest, row))
            key = lesson["check"] if scope == "improve" else None
            if scope == "improve" and "command_set" not in entry["adaptation"]:
                unbound.add(lesson["id"])
            groups.setdefault(key, []).append((digest, row))
            break
    # Begin shares one window. An investigation has one slot per matching check.
    for key, group in groups.items():
        limit = WORKFLOW_LIMIT if key is None else 1
        older = group[-limit - 1] if len(group) > limit else None
        for index, (digest, row) in enumerate(group):
            returning = None
            if index >= len(group) - limit:
                row["eligible"] = row["id"] not in unbound
                if older and older[1]["id"] not in unbound:
                    returning, lesson = older
                    row["resurfaces"] = {k: lesson[k] for k in ("id", "check", "lesson")}
            row["effect"] = _digest([digest, row["eligible"], returning])
    return rows


def review(ctx: Context) -> dict:
    """Preview each withdrawal independently, without reading run histories."""
    live, _ = intent.current(intent.read_entries(ctx))
    rows = _review_rows(live)
    withdrawn = _target_withdrawals(ctx) if rows else set()
    for digest, row in rows:
        row["guarded_rollback"] = f"{row['rollback']} --if-effect {row['effect']}"
        if digest in withdrawn:
            row["notice"] = ("The local target records a withdrawal for this approval. "
                             "Check which advice applies here. Required checks still apply.")
    return {"read_only": True, "impact": _IMPACT, "lessons": [row for _, row in rows]}


def _proposal() -> tuple[dict, dict]:
    try:
        data = json.loads(given(), object_pairs_hook=improvement_trial._object)
    except (ValueError, RecursionError):
        raise FactoryError("invalid_proposal", "Supply one JSON proposal on standard input.") from None
    if not (isinstance(data, dict) and set(data) == {"scope", "check", "reason", "lesson", "trial"}
            and data["scope"] in _SCOPES and all(_line(data[key]) for key in ("check", "reason", "lesson"))):
        raise FactoryError("invalid_proposal", "Supply scope (workflow or improve), check, reason, lesson and trial. "
                           "Use one plain line of up to 500 characters per text field.")
    trial = data["trial"]
    review = improvement_trial.evaluate(trial)
    if trial["schema"] != 2 or review["decision"] != "review" or len(trial["sources"]) != 2:
        raise FactoryError("invalid_proposal", "Use a schema 2 trial with two source tickets and a review verdict. "
                           "Inspect the comparison with improve --trial.")
    return data, review


def _evidence(ctx: Context, check: str, trial: dict) -> tuple[dict, list[str], improve._Commands]:
    records = runs.list_runs(ctx)
    sources = trial["sources"]
    report = improve.report(ctx, brief=True, ticket=sources[0], check=check, records=records)
    evidence = next((lead["evidence"] for lead in report["recommendations"] if lead["check"] == check), None)
    if not (evidence and evidence["comparison"] and set(evidence["examples"]) == set(sources)):
        raise FactoryError("invalid_proposal", "Use the two failing examples of a repeated check with a comparable pass. "
                           "Refresh improve --brief for the first source ticket.")
    if any(case["id"] == evidence["comparison"] for case in trial["cases"]):
        raise FactoryError("invalid_proposal", "Keep the comparison ticket out of the trial cases.")
    # Bind the approval to actual verdicts, including private command identities. Never publish these histories.
    tickets = {*sources, evidence["comparison"]}
    proofs = []
    commands = {}
    for row in records:
        if row["ticket"] in tickets:
            events = [event for event in row.get("history", []) if isinstance(event, dict)
                      and event.get("event") in ("verdict", "rerun")]
            proofs.append(_digest([row["ticket"], events]))
            if row["ticket"] == sources[0]:
                improve._outcomes(row, commands, {check})
    return evidence, sorted(proofs), commands[check]


def _revoke(ctx: Context, entries: list[dict], digest: str, effect: str | None) -> dict:
    # A carried lesson can be assigned a different local ID after switching branches.
    live, _ = intent.current(entries)
    targets = [row for approval, row in _review_rows(live) if approval == digest]
    if len(targets) != 1:
        raise FactoryError("invalid_proposal", "Choose one active improvement digest from improve --review.")
    if effect is not None and targets[0]["effect"] != effect:
        raise FactoryError("stale_proposal", "The withdrawal effect changed. Check sstack improve --review again.")
    target = targets[0]["id"]
    result = intent.append(ctx, "note", _withdrawal_text(digest), supersedes=[target],
                           expected_entries=entries, revokes=digest)
    return {**result, "revoked": target, "changed": True}


def command(args: argparse.Namespace, ctx: Context) -> dict:
    """Preview without state. Recheck the same input and project at the point of approval."""
    if not args.propose and (project.unattended(ctx) or (args.session and project.unattended(ctx, args.session))):
        raise FactoryError("attended_only", "An attended session must confirm or revoke an improvement.")
    entries = intent.read_entries(ctx)
    if args.revoke is not None:
        return _revoke(ctx, entries, args.revoke, args.if_effect)
    data, review = _proposal()
    scope, check = data["scope"], data["check"]
    evidence, proofs, commands = _evidence(ctx, check, data["trial"])
    text = f"[{scope}/{check}] {data['lesson']}"
    retry = bool(args.approve and entries and _lesson(entries[-1], scope)
                 and entries[-1]["adaptation"]["digest"] == args.approve)
    prior = entries[:-1] if retry else entries
    live, _ = intent.current(prior)
    for entry in live:
        if entry.get("text") == text and _lesson(entry, scope):
            raise FactoryError("already_active", f"This lesson is already active as {entry['id']}.")
    basis = _digest([str(ctx.state.resolve()), prior, data, evidence, proofs])
    meta = {"scope": scope, "check": check, "basis": basis}
    if scope == "improve":
        meta["command_set"] = _digest([basis, sorted(commands)])
    digest = _binding(meta, text)
    target = intent._next_id(prior)
    rollback = f"sstack improve --revoke {digest}"
    if args.propose:
        return {"read_only": True, "digest": digest, "scope": scope, "check": check, "reason": data["reason"],
                "impact": _IMPACT + (" Priority requires the first ticket's exact failed commands." if scope == "improve" else ""),
                "change": {"type": "lesson", "source": "developer", "text": text},
                "evidence": evidence, "trial": review, "rollback": rollback}
    if args.approve != digest or (retry and entries[-1]["id"] != target):
        raise FactoryError("stale_proposal", "The proposal, evidence or project changed. Review improve --propose again.")
    if not retry:
        meta["digest"] = digest
        intent.append(ctx, "lesson", text, expected_entries=prior, adaptation=meta)
    return {"id": target, "changed": not retry, "scope": scope, "check": check, "digest": digest, "rollback": rollback}

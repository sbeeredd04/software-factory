"""Advisory progress observations. They never change the run or the Stop hook's progress fingerprint."""

from __future__ import annotations

import argparse
import json
import re
import stat
import sys
from pathlib import Path

from factory_cli import runs, tickets
from factory_cli.common import Context, FactoryError, is_text, now, write_json

LIMIT = 24
_FIELDS = {"criterion", "outcome", "evidence", "change", "next"}
_OUTCOMES = ("observed", "refuted", "stalled", "deferred")
_ADVICE = {
    "repeated_failure": "The same checks failed again. Test a different explanation before retrying.",
    "stalled": "Two attempts reported no new evidence. Choose a test that distinguishes the remaining explanations.",
    "repeated_evidence": "The same criterion and observation recurred. Compare a different case or record the blocker.",
    "side_investigations": "Two findings were deferred in sequence. Return to the assigned criterion.",
    "observations_unreadable": "Local notes are unreadable. Recover them before recording more observations.",
}


def _invalid() -> FactoryError:
    return FactoryError("invalid_progress", "Provide criterion, outcome (observed, refuted, stalled or deferred), "
                        "evidence, change and next as single-line strings of 1 to 320 characters in one JSON object.")


def _fields(data: object) -> dict:
    if not isinstance(data, dict) or set(data) != _FIELDS:
        raise _invalid()
    if any(not isinstance(v, str) or not 1 <= len(v) <= 320 or not v.strip() or not v.isprintable()
           or not is_text(v) for v in data.values()):
        raise _invalid()
    if data["outcome"] not in _OUTCOMES:
        raise _invalid()
    return {k: v.strip() for k, v in data.items()}


def _unique(pairs: list) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise _invalid()
    return fields


def _input() -> dict:
    try:
        raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.buffer.read(8193)
        if not raw or len(raw) > 8192:
            raise _invalid()
        return _fields(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique))
    except (ValueError, RecursionError) as exc:
        raise _invalid() from exc


def _path(ctx: Context, ticket: str) -> Path:
    name = tickets.validate_id(ticket) + ".json"
    path = ctx.state / "cache" / "progress" / name
    if any(p.is_symlink() for p in (path, path.parent, path.parent.parent, ctx.state)):
        raise FactoryError("corrupt_state", "The progress cache must not be a symbolic link.")
    return path


def observations(ctx: Context, record: dict) -> list[dict]:
    """The retained worker reports for one ticket, in order. Proposed next actions are data only."""
    path = _path(ctx, record["ticket"])
    try:
        info = path.stat()
    except FileNotFoundError:
        return []
    try:
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT * 8192:
            raise ValueError
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
        if (not isinstance(data, dict) or set(data) != {"schema", "ticket", "notes"}
                or type(data["schema"]) is not int or data["schema"] != 1 or data["ticket"] != record["ticket"]):
            raise ValueError
        notes = data.get("notes")
        if not isinstance(notes, list) or len(notes) > LIMIT:
            raise ValueError
        for note in notes:
            if not isinstance(note, dict) or not isinstance(note.get("at"), str) or not re.fullmatch(
                    r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", note["at"]):
                raise ValueError
            _fields({k: v for k, v in note.items() if k != "at"})
        return notes
    except (FactoryError, ValueError, RecursionError) as exc:
        raise FactoryError("corrupt_state", "Invalid progress observations. Restore the cache before recording more.") from exc


def _failures(history: list) -> bool:
    """Only the latest pair of verdicts. Never copy user-provided check names or logs to the summary."""
    previous = None
    for event in reversed(history):
        if not isinstance(event, dict) or event.get("event") != "verdict":
            continue
        detail = event.get("detail")
        if not isinstance(detail, dict) or detail.get("verdict") != "fail":
            return False
        items = detail.get("evidence")
        if not isinstance(items, list):
            return False
        failed = set()
        for item in items:
            if not isinstance(item, dict) or item.get("result") not in ("fail", "error"):
                continue
            # A feature can have several commands under the same check name.
            label, command = item.get("check"), item.get("command", "")
            if not isinstance(label, str) or not label or not isinstance(command, str):
                return False
            failed.add((label, command))
        if not failed:
            return False
        if previous is not None:
            return failed == previous
        previous = failed
    return False


def _key(note: dict, field: str) -> str:
    return " ".join(note[field].casefold().split())


def _repeated_evidence(work: list[dict]) -> bool:
    current = work[-1]
    same = [n for n in work[:-1] if _key(n, "criterion") == _key(current, "criterion")
            and _key(n, "evidence") == _key(current, "evidence")]
    if not same:
        return False
    # Two controls can rule out different causes while producing the same output.
    # Bound the exception so rewording a conclusion cannot silence a longer loop.
    return not (len(same) == 1 and same[0]["outcome"] == current["outcome"] == "refuted"
                and _key(same[0], "change") != _key(current, "change"))


def _summary(record: dict, notes: list[dict], unreadable: bool = False) -> dict:
    work = [n for n in notes if n["outcome"] != "deferred"]
    side = [n for n in notes if n["outcome"] == "deferred"]
    signals = []
    if _failures(record.get("history") or []):
        signals.append("repeated_failure")
    if len(work) >= 2:
        recent = _key(work[-1], "criterion")
        if work[-1]["outcome"] == work[-2]["outcome"] == "stalled" and recent == _key(work[-2], "criterion"):
            signals.append("stalled")
        elif _repeated_evidence(work):
            signals.append("repeated_evidence")
    if len(notes) >= 2 and all(n["outcome"] == "deferred" for n in notes[-2:]):
        signals.append("side_investigations")
    if unreadable:
        signals.append("observations_unreadable")
    return {"ticket": record.get("ticket"), "mode": "observe", "count": len(notes),
            "latest": work[-1] if work else None, "deferred_count": len(side),
            "latest_deferred": side[-1] if side else None, "signals": signals,
            "advice": [_ADVICE[s] for s in signals]}


def snapshot(record: dict, ctx: Context | None = None) -> tuple[dict, list[dict] | None]:
    """Read once so the advice and any freshness check see the same observations."""
    try:
        notes = observations(ctx, record) if ctx else []
    except (FactoryError, OSError):
        return _summary(record, [], unreadable=True), None
    return _summary(record, notes), notes


def summary(record: dict, ctx: Context | None = None) -> dict:
    """Without a context, use only the recorded verdict history. Advice never controls a transition."""
    return snapshot(record, ctx)[0]


def record(ctx: Context, ticket: str, session: str, data: dict) -> dict:
    note = _fields(data)
    with runs._open_record(ctx, tickets.validate_id(ticket)) as run:
        if run.get("ticket") != ticket:
            raise FactoryError("corrupt_state", "The run record names a different ticket.")
        runs._check_session(ctx, ticket, session, live=True)
        if run["phase"] in runs.IDLE:
            raise FactoryError("idle_run", f"cannot add a progress observation while run '{ticket}' is {run['phase']}")
        notes = observations(ctx, run)
        if notes and all(notes[-1][k] == value for k, value in note.items()):
            return {**_summary(run, notes), "recorded": False}
        notes.append({**note, "at": now()})
        if len(notes) > LIMIT:
            # Deferrals must not displace the on-task pair used by the stall check.
            pair = [i for i, n in enumerate(notes) if n["outcome"] != "deferred"][-2:]
            del notes[next(i for i in range(len(notes)) if i not in pair)]
        write_json(_path(ctx, ticket), {"schema": 1, "ticket": ticket, "notes": notes})
        return {**_summary(run, notes), "recorded": True}


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    if args.record:
        if not args.session or not args.session.strip():
            raise FactoryError("no_session", "Use --session S to record an observation on your active run.")
        return record(ctx, args.ticket, args.session, _input())
    run = runs._require(ctx, tickets.validate_id(args.ticket))
    if run.get("ticket") != args.ticket:
        raise FactoryError("corrupt_state", "The run record names a different ticket.")
    advice, notes = snapshot(run, ctx)
    if args.history:
        advice["history"] = notes
    return advice


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("progress", help="inspect advisory signals or record a worker observation")
    parser.add_argument("ticket", metavar="ID")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true", help="read one observation from standard input as JSON")
    mode.add_argument("--history", action="store_true", help="include retained local observations, oldest first")
    parser.add_argument("--session", metavar="S", help="live claim owner, required to record")
    parser.set_defaults(func=_command)

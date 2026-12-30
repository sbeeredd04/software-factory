"""Fuel caps (DE11, director decision D5): turns and estimated USD per run and per UTC day.

The Stop hook charges each ended turn. Hook inputs carry no cost (hooks reference, Stop input),
so the USD figure is an estimate: the assistant usage in the session transcript, and in its
subagents' transcripts (<session>/subagents/*.jsonl, each with its own offset), since the last read, each message id counted once, priced at list price (PRICES). The transcript format is not
documented and the file may lag the last message at Stop, which is then charged at the next
Stop. An unknown model is priced at the highest rate. Offsets are kept one entry per session (_groups),
each file by its name with its offset and a hash of its last message id; they are pruned a whole session at a
time (_prune): a session no Stop charged in KEEP_DAYS goes, and past KEEP_FILES settled sessions go, oldest
first; the charging session and the week's unsettled sessions stay. Settle drops a session's ids and keeps
its offsets, so a later Stop does not charge the session again. Turns and USD go to the UTC day and, split
evenly, to the runs the session owns (continuation.owned).

Caps are the director's, in [authority] (spend_cap_run_usd, spend_cap_day_usd, turn_cap_run,
turn_cap_day; 0 is no cap). They bind unattended work: a run claimed unattended that reaches its
cap is parked at Stop and refused a claim (fuel_exhausted); an unattended session that spent the
day's cap may stop, and next offers it nothing until the next UTC day. The ledger is
.factory/autopilot/fuel.json, kernel state. A headless run the re-waker launched reports
total_cost_usd in its --output-format json result (code.claude.com/docs/en/headless); settle()
puts that figure in place of the session's transcript estimate, once (sessions[id].estimate false).
The documented figure is itself a client-side estimate, but not a transcript parse.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import timedelta
from pathlib import Path

from factory_cli import authority, project
from factory_cli.common import Context, FactoryError, file_lock, now, parse_time, read_json, write_json

LEDGER = ("autopilot", "fuel.json")
KEEP_DAYS = 7  # a session no Stop charged for this long loses its offsets
KEEP_FILES = 2000  # past this many other offsets, settled sessions lose theirs, oldest first
IDS = 1  # message ids kept per transcript (a short hash of each)
# USD per million tokens: input, 5m cache write, 1h cache write, cache read, output.
# platform.claude.com/docs/en/about-claude/pricing, read 2026-12-14.
PRICES = {
    "claude-fable-5-2": (8.0, 10.0, 16.0, 0.20, 40.0),
    "claude-opus-5-5": (4.0, 5.0, 8.0, 0.20, 20.0),
    "claude-sonnet-5-5": (2.0, 2.5, 4.0, 0.10, 10.0),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
    "claude-opus-5": (5.0, 6.25, 10.0, 0.50, 25.0),
    "claude-sonnet-5": (2.0, 2.5, 4.0, 0.20, 10.0),
}
HAIKU_LONG = (0.50, 0.625, 1.0, 0.05, 2.50)  # prompts over 100,000 tokens
HIGHEST = "claude-fable-5-2"


def _rates(model: str, prompt: int) -> tuple[float, ...]:
    name = next((key for key in sorted(PRICES, key=len, reverse=True) if model.startswith(key)), HIGHEST)
    return HAIKU_LONG if name == "claude-haiku-5-5" and prompt > 100_000 else PRICES[name]


def cost(model: str, usage: dict) -> float:
    def count(key: str, where: dict = usage) -> int:
        value = where.get(key)
        return value if isinstance(value, int) and value > 0 else 0
    split = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
    hour = count("ephemeral_1h_input_tokens", split)
    five = max(count("cache_creation_input_tokens") - hour, 0)
    tokens = (count("input_tokens"), five, hour, count("cache_read_input_tokens"), count("output_tokens"))
    rates = _rates(model, tokens[0] + five + hour + tokens[3])
    return sum(n * r for n, r in zip(tokens, rates)) / 1_000_000


def _read(path: Path, seen: dict) -> float:
    """USD of the complete transcript lines past seen['offset']; each message id charged once."""
    try:
        with path.open("rb") as handle:
            handle.seek(int(seen.get("offset", 0)))
            chunk = handle.read()
    except OSError:
        return 0.0
    chunk = chunk[: chunk.rfind(b"\n") + 1]
    seen["offset"] = int(seen.get("offset", 0)) + len(chunk)
    order = list(seen.get("ids", []))
    ids = set(order)
    usd = 0.0
    for line in chunk.decode(errors="replace").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = item.get("message") if isinstance(item, dict) and item.get("type") == "assistant" else None
        if not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
            continue
        mid = _short(str(message.get("id") or ""))
        if mid and mid in ids:
            continue
        ids.add(mid)
        order.append(mid)
        usd += cost(str(message.get("model") or ""), message["usage"])
    seen["ids"] = order[-IDS:]  # a message's lines are adjacent: only the latest can go on past this read
    return usd


def _short(mid: str) -> str:
    """A message id as kept in the ledger: 10 hex digits of its SHA-1, enough to tell adjacent messages apart."""
    return hashlib.sha1(mid.encode()).hexdigest()[:10] if mid else ""


def _name(main: Path, log: Path) -> str:
    """A transcript's key in its session's entry: "." for the session transcript, else the subagent file name."""
    return "." if log == main else log.name


def _transcripts(main: Path) -> list[Path]:
    """The session transcript and its subagents' (<session>/subagents/*.jsonl), each read from its own offset."""
    subagents = main.with_suffix("") / "subagents"
    return [main, *(sorted(subagents.glob("*.jsonl")) if subagents.is_dir() else [])]


def caps(ctx: Context) -> dict:
    try:
        table = authority.table(ctx)
    except FactoryError:
        table = {}
    return {"run_usd": float(table.get("spend_cap_run_usd", 0)), "day_usd": float(table.get("spend_cap_day_usd", 0)),
            "run_turns": int(table.get("turn_cap_run", 0)), "day_turns": int(table.get("turn_cap_day", 0))}


def ledger(ctx: Context) -> dict:
    path = ctx.state.joinpath(*LEDGER)
    return read_json(path) if path.is_file() else {"schema": 1, "transcripts": {}, "runs": {}, "days": {}}


def today() -> str:
    return now()[:10]


def _add(table: dict, key: str, turns: int, usd: float) -> None:
    spent = table.setdefault(key, {"turns": 0, "usd": 0.0})
    spent["turns"] += turns
    spent["usd"] = round(spent["usd"] + usd, 6)


def charge(ctx: Context, event: dict, tickets: list[str]) -> None:
    """One ended turn: the day and each owned run get a turn and their share of the new USD."""
    path = ctx.state.joinpath(*LEDGER)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.parent / ".fuel.lock"):
        data = ledger(ctx)
        usd = 0.0
        transcript = event.get("transcript_path")
        session = str(event.get("session_id") or "")
        if isinstance(transcript, str) and transcript:
            groups, main = _groups(data), Path(transcript)
            owner = session or transcript
            group = _take(groups, owner, transcript)
            for log in _transcripts(main):
                offset, _, last = str(group["files"].get(_name(main, log)) or "0").partition(":")
                seen = {"offset": int(offset) if offset.isdigit() else 0, "ids": [last] if last else []}
                usd += _read(log, seen)
                group["files"][_name(main, log)] = f"{seen['offset']}:{seen['ids'][-1] if seen['ids'] else ''}"
            group["at"] = now()
            groups[owner] = group  # put back last: the order is the charge order
            _prune(groups, owner, {sid for sid, entry in data.get("sessions", {}).items()
                                   if isinstance(entry, dict) and entry.get("estimate") is False})
        _add(data.setdefault("days", {}), today(), 1, usd)
        for ticket in tickets:
            _add(data.setdefault("runs", {}), ticket, 1, usd / len(tickets))
        _note_session(data, session, usd, tickets)
        write_json(path, data)


def _groups(data: dict) -> dict:
    """The offsets, one entry per session: {"main": transcript path, "at": last charge, "files": {name:
    "offset:last id hash"}}. An entry in another shape (an older ledger) is dropped: its files are charged again."""
    groups = data.setdefault("transcripts", {})
    for key in [key for key, group in groups.items() if not (isinstance(group, dict) and isinstance(group.get("files"), dict))]:
        groups.pop(key)
    return groups


def _take(groups: dict, owner: str, transcript: str) -> dict:
    """This session's entry, with the offsets another session id kept for the same transcript (a resume)."""
    group = groups.pop(owner, None) or {"main": transcript, "files": {}}
    for key in [key for key, other in groups.items() if other.get("main") == transcript]:
        group["files"] = {**groups.pop(key)["files"], **group["files"]}
    group["main"] = transcript
    return group


def _prune(groups: dict, owner: str, settled_ids: set[str]) -> None:
    """Drop offsets a whole session at a time: a session no Stop charged in KEEP_DAYS, then, while more than
    KEEP_FILES other offsets are kept, settled sessions, oldest first. The charging session and the
    unsettled sessions of the week are never dropped, so no running session is charged again. A dropped
    file read again (a session resumed later) is charged again from its start: an overcharge, so a cap
    binds early, never late."""
    cutoff = parse_time(now()) - timedelta(days=KEEP_DAYS)

    def last(key: str) -> float:
        try:
            return parse_time(str(groups[key].get("at"))).timestamp()
        except ValueError:
            return 0.0
    others = [key for key in groups if key != owner]
    for key in [key for key in others if last(key) < cutoff.timestamp()]:
        groups.pop(key)
    others = [key for key in groups if key != owner]
    count = sum(len(groups[key]["files"]) for key in others)
    settled = [key for key in others if key in settled_ids or groups[key].get("settled")]
    for key in sorted(settled, key=last):
        if count <= KEEP_FILES:
            break
        count -= len(groups.pop(key)["files"])


def _note_session(data: dict, session: str, usd: float, tickets: list[str]) -> None:
    """Keep what each session was charged, so a headless run's own cost can replace the estimate."""
    if not session:
        return
    sessions = data.setdefault("sessions", {})
    entry = sessions.setdefault(session, {"usd": 0.0, "estimate": True, "day": today(), "runs": {}})
    if not entry.get("estimate", True):
        return  # already settled from the run's result
    entry["usd"] = round(entry["usd"] + usd, 6)
    entry["day"] = today()
    for ticket in tickets:
        entry["runs"][ticket] = round(entry["runs"].get(ticket, 0.0) + usd / len(tickets), 6)
    for old in list(sessions)[:-200]:
        sessions.pop(old)


def settle(ctx: Context, session: str, actual: float, ticket: str | None = None) -> bool:
    """Replace a session's transcript estimate with the total_cost_usd its headless run reported.
    The difference goes to the day of its last charge and to its runs in proportion; once only. A session
    no Stop hook charged pays it all to ticket, the run it was launched for."""
    path = ctx.state.joinpath(*LEDGER)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.parent / ".fuel.lock"):
        data = ledger(ctx)
        sessions = data.setdefault("sessions", {})
        entry = sessions.get(session) or {"usd": 0.0, "estimate": True, "day": today(), "runs": {}}
        if not entry.get("estimate", True):
            return False
        delta, estimated, shares = actual - entry["usd"], entry["usd"], entry.get("runs") or {}
        if not shares and ticket:
            shares = {ticket: 0.0}
        days = data.setdefault("days", {})
        _add(days, entry.get("day") or today(), 0, delta)
        for ticket, share in shares.items():
            _add(data.setdefault("runs", {}), ticket, 0,
                 delta * (share / estimated if estimated > 0 else 1 / len(shares)))
        sessions[session] = {"usd": round(actual, 6), "estimate": False, "day": entry.get("day") or today(),
                             "runs": shares}
        group = _groups(data).get(session)
        if group:  # settled: keep the offsets, so a later Stop cannot charge it all again; drop it first past KEEP_FILES
            group["files"] = {name: str(kept).partition(":")[0] for name, kept in group["files"].items()}
            group["settled"] = True
        write_json(path, data)
    return True


def remaining_usd(ctx: Context, ticket: str | None) -> float | None:
    """USD left before the first cap the run or the day would reach; None with no USD cap."""
    limit, data = caps(ctx), ledger(ctx)
    left = []
    if limit["day_usd"] > 0:
        left.append(limit["day_usd"] - data.get("days", {}).get(today(), {}).get("usd", 0.0))
    if ticket and limit["run_usd"] > 0:
        left.append(limit["run_usd"] - data.get("runs", {}).get(ticket, {}).get("usd", 0.0))
    return min(left) if left else None


def _over(spent: dict | None, usd_cap: float, turn_cap: int) -> bool:
    spent = spent or {}
    return (usd_cap > 0 and spent.get("usd", 0) >= usd_cap) or (turn_cap > 0 and spent.get("turns", 0) >= turn_cap)


def spent_runs(ctx: Context) -> set[str]:
    """One ledger read for the whole queue, including launches settled before a run was created."""
    limit = caps(ctx)
    return {ticket for ticket, spent in ledger(ctx).get("runs", {}).items()
            if _over(spent, limit["run_usd"], limit["run_turns"])}


def run_over(ctx: Context, ticket: str) -> bool:
    limit = caps(ctx)
    return _over(ledger(ctx).get("runs", {}).get(ticket), limit["run_usd"], limit["run_turns"])


def day_over(ctx: Context) -> bool:
    limit = caps(ctx)
    return _over(ledger(ctx).get("days", {}).get(today()), limit["day_usd"], limit["day_turns"])


def binds(ctx: Context, record: dict | None = None, host: str | None = None) -> bool:
    """Caps bind unattended work: this session, or a run claimed unattended."""
    return project.unattended(ctx, host) or bool((record or {}).get("unattended"))


def at_stop(ctx: Context, event: dict) -> bool:
    """Charge the turn, park owned runs over their cap; True when an unattended day is spent (allow the stop)."""
    from factory_cli import ask, claims, continuation, runs  # they import modules that import this one

    if not ctx.state.is_dir():
        return False
    host = str(event.get("session_id") or "")
    held = continuation.owned(ctx, host, event.get("cwd"))
    charge(ctx, event, [record["ticket"] for record in held])
    for record in held:
        ticket = record["ticket"]
        lock = claims.read_lock(runs.runs_dir(ctx), ticket) or {}
        if not (binds(ctx, record, host) and run_over(ctx, ticket) and lock.get("session")):
            continue
        question = ask.render(f"raise the fuel cap for run {ticket}, or rescope it",
                              "more model spend on this run (factory fuel show)", "none: the lane keeps its work",
                              f"{ticket} stays parked; other tickets go on", f"raise the cap for {ticket}?")
        try:
            runs.advance(ctx, ticket, "parked", str(lock["session"]), "fuel cap reached", question)
        except FactoryError:
            continue  # in verify, or already moved: the claim refusal still holds it
    return project.unattended(ctx, host) and day_over(ctx)


def refuse_claim(ctx: Context, record: dict) -> None:
    if not binds(ctx, record):
        return
    if run_over(ctx, record["ticket"]):
        raise FactoryError("fuel_exhausted", f"run '{record['ticket']}' has spent its fuel cap "
                           "(factory fuel show); it stays parked")
    if day_over(ctx):
        raise FactoryError("fuel_exhausted", "today's fuel cap is spent (factory fuel show); no claim until the next UTC day")


def _show(args: argparse.Namespace, ctx: Context) -> dict:
    del args
    data = ledger(ctx)
    sessions = {sid: {"usd": entry["usd"], "estimate": entry.get("estimate", True)}
                for sid, entry in data.get("sessions", {}).items()}
    return {"estimate": True, "caps": caps(ctx), "day": today(), "days": data.get("days", {}), "runs": data.get("runs", {}),
            "sessions": sessions}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `fuel show`."""
    parser = sub.add_parser("fuel", help="fuel caps: turns and estimated USD per run and per UTC day")
    inner = parser.add_subparsers(dest="fuel_command", required=True)
    inner.add_parser("show", help="print the caps and the spend so far").set_defaults(func=_show)

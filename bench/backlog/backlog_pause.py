"""Account usage-limit pauses for a backlog trial. Standard library only.

A session that the account's usage limit stopped is not a session of the trial. Its result object
carries api_error "usage_limit_reached" and a final message such as "You've hit your 5-hour limit ·
resets 7pm (UTC)" (bench/results/20261211T154418Z). The harness does not count it, grade it,
snapshot it or charge it to a cap; the pause record keeps its cost and turns. The trial sleeps until
the stated reset plus GRACE, or POLL seconds when no reset time can be read (or the stated time has
already passed), and then runs a fresh session. Pauses are summed per trial: a wait that would take
the sum past max_seconds is not slept, and the trial stops, void, with stop reason usage_limit.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

GRACE = 120.0  # seconds after the stated reset
POLL = 600.0  # seconds between attempts when no reset time can be used
LATE = 3600.0  # a stated clock time at most this far in the past is today's, not tomorrow's
LIMIT_API_ERROR = "usage_limit_reached"
LIMIT_TEXT = re.compile(r"\bhit your\b[^\n]{0,40}?\blimit\b|\busage limit\b", re.IGNORECASE)
RESET = re.compile(
    r"\bresets?\s+(?:at\s+)?(?:(?P<mon>[a-z]{3})[a-z]*\.?\s+(?P<day>\d{1,2}),?\s+(?:at\s+)?)?"
    r"(?P<hour>\d{1,2})(?::(?P<min>\d{2}))?\s*(?P<ampm>[ap]m)\s*\((?P<tz>[^)]+)\)", re.IGNORECASE)
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
TEXT_KEYS = ("result_tail", "stderr_tail", "stdout_tail")


def limit_message(ran: dict) -> str | None:
    """The usage-limit line when the account's usage limit stopped this run, else None. The text
    match counts only on a failed run that no cap stopped, so a product that prints "limit" or a
    clean final message that says "hit your" is never read as a limit."""
    found = next((m for key in TEXT_KEYS for m in [_line(str(ran.get(key) or ""))] if m), None)
    if ran.get("api_error") == LIMIT_API_ERROR:
        return found or LIMIT_API_ERROR
    capped = ran.get("exit_code") == 124 or str(ran.get("subtype") or "").startswith("error_max")
    failed = ran.get("is_error") is True or ran.get("exit_code") not in (0, None)
    return found if failed and not capped else None


def _line(text: str) -> str | None:
    hit = LIMIT_TEXT.search(text)
    if hit is None:
        return None
    start, end = text.rfind("\n", 0, hit.start()) + 1, text.find("\n", hit.end())
    return text[start:end if end >= 0 else len(text)].strip()[:300]


def _zone(name: str):
    if name.strip().upper() in ("UTC", "GMT", "Z"):
        return timezone.utc
    try:
        return ZoneInfo(name.strip())
    except (ZoneInfoNotFoundError, ValueError):
        return None


def reset_at(message: str, seen: float) -> float | None:
    """The epoch second the message says the limit resets, read against seen (when it was shown).
    A clock time alone is its next occurrence, except that one at most LATE in the past is today's.
    None when there is no time, no zone in parentheses, or a zone or date that does not exist."""
    hit = RESET.search(message)
    zone = _zone(hit["tz"]) if hit else None
    if zone is None or not 1 <= int(hit["hour"]) <= 12 or int(hit["min"] or 0) > 59:
        return None
    hour, minute = int(hit["hour"]) % 12 + (12 if hit["ampm"].lower() == "pm" else 0), int(hit["min"] or 0)
    now = datetime.fromtimestamp(seen, zone)
    if hit["mon"]:
        if hit["mon"].lower() not in MONTHS:
            return None
        try:
            at = datetime(now.year, MONTHS.index(hit["mon"].lower()) + 1, int(hit["day"]), hour, minute, tzinfo=zone)
        except ValueError:
            return None
        return (at.replace(year=now.year + 1) if at.timestamp() < seen - 180 * 86400 else at).timestamp()
    at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return (at + timedelta(days=1) if at.timestamp() < seen - LATE else at).timestamp()


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Pauser:
    """How a trial waits out a usage limit. clock and sleep are injectable for tests."""
    max_seconds: float = 24 * 3600.0
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    note: Callable[[str], None] | None = None

    def pause(self, k: int, ran: dict, message: str, paused: float) -> dict:
        """Sleep until session k can run again; paused is what the trial has slept so far. The
        record's void is True, and nothing is slept, when the wait would pass max_seconds."""
        seen = self.clock()
        reset = reset_at(message, seen)
        left = self.max_seconds - paused
        polling = reset is None or reset + GRACE <= seen
        wait = min(POLL, left) if polling else reset + GRACE - seen
        void = left <= 0 or wait > left
        record = {"session": k, "message": message, "seen_at": _iso(seen),
                  "resets_at": None if reset is None else _iso(reset), "polling": polling,
                  "seconds": 0.0 if void else round(wait, 1), "void": void,
                  **{key: ran.get(key) for key in ("cost_usd", "num_turns", "wall_seconds")}}
        if self.note is not None:
            self.note(f"usage limit before session {k} counted: " + (
                f"void, {round(paused)} s paused of {round(self.max_seconds)} s" if void else
                f"sleeping {round(wait)} s" + ("" if polling else f" until {record['resets_at']} + {round(GRACE)} s")))
        if not void:
            self.sleep(wait)
        return record


def pause_fields(pauses: list[dict]) -> dict:
    """The row's pause summary: how many, the seconds slept, and every record."""
    return {"pause_count": len(pauses), "pause_seconds": round(sum(p["seconds"] for p in pauses), 1),
            "pauses": pauses}

"""Checks that make two self-reported parts of an audit draft verifiable against the files.

A drop of a `todo_no_ticket`, `bare_suppression` or `code_only_suppression` candidate must
quote its reason: text found within two lines of the candidate. For a TODO the quote must hold a
ticket id or link; for a suppression it must hold an issue reference (#123, owner/repo#123,
ENG-4, a link) or at least two words that are not the directive or its error codes. A drop that fails stays a finding. Each `covered` entry carries
the file's line count and its last non-empty line, so a file counts as read only when both match.
"""

from __future__ import annotations

import re
from pathlib import Path

from factory_cli import audit_cite
from factory_cli.audit_comments import SUPPRESS, TICKET
from factory_cli.common import FactoryError

QUOTED_DROPS = ("todo_no_ticket", "bare_suppression", "code_only_suppression")
WINDOW = 2
MIN_TICKET = 3
DIRECTIVE = {"noqa", "type", "ignore", "pyright", "pylint", "disable", "enable", "nosec", "eslint", "next", "line",
             "ts", "expect", "error", "nocheck", "nolint", "rubocop"}


def _lines(project: Path, rel: str, cache: dict) -> list[str] | None:
    return audit_cite._lines(project, rel, cache)


def _directive_words(line: str) -> set[str]:
    words = {w.lower() for m in SUPPRESS.finditer(line) for w in re.findall(r"[A-Za-z]{2,}", m.group(0))}
    return words | DIRECTIVE


def drop_problem(project: Path, candidate: dict, quote: object, cache: dict) -> str | None:
    """Why a quoted drop of this candidate does not hold, or None when it holds."""
    rel, line, rule = candidate["path"], candidate["line"], candidate["rule"]
    if not isinstance(quote, str) or not quote.strip():
        return f"needs quote: the reason text copied from within {WINDOW} lines"
    lines = _lines(project, rel, cache) or []
    wanted = audit_cite._norm(quote)
    window = lines[max(0, line - 1 - WINDOW): line + WINDOW]
    ticket = TICKET.search(wanted)
    shortest = MIN_TICKET if ticket else audit_cite.MIN_QUOTE
    if len(wanted) < shortest or not any(wanted in audit_cite._norm(text) for text in window):
        return f"the quote is not on {rel} lines {max(1, line - WINDOW)}-{line + WINDOW}"
    if rule == "todo_no_ticket":
        return None if ticket else "a TODO is dropped only by quoting its ticket id or link"
    if ticket:
        return None
    directive = _directive_words(lines[line - 1] if line <= len(lines) else "")
    prose = [w for w in re.findall(r"[A-Za-z]{2,}", wanted) if w.lower() not in directive]
    return None if len(prose) >= 2 else "the quote is the suppression or its error code, not a reason"


def _line_count(lines: list[str]) -> int:
    return len(lines) - 1 if lines and lines[-1] == "" else len(lines)


def covered_paths(entries: list) -> list[str]:
    return [e["path"] for e in entries if isinstance(e, dict) and isinstance(e.get("path"), str)]


def covered_problems(project: Path, entries: object) -> list[str]:
    """Each covered entry must be {path, lines, last} matching the file."""
    if not isinstance(entries, list):
        return ["covered must be a list of {path, lines, last}"]
    problems, cache = [], {}
    for index, entry in enumerate(entries, 1):
        if not (isinstance(entry, dict) and isinstance(entry.get("path"), str) and isinstance(entry.get("lines"), int)
                and not isinstance(entry.get("lines"), bool) and isinstance(entry.get("last"), str)):
            problems.append(f"covered {index} needs path, lines (the line count) and last (the last non-empty line)")
            continue
        rel = entry["path"]
        lines = _lines(project, rel, cache)
        if lines is None:
            problems.append(f"{rel} is not a readable file in the project")
            continue
        count = _line_count(lines)
        filled = [text for text in lines if text.strip()]
        last = audit_cite._norm(filled[-1]) if filled else ""
        wanted = audit_cite._norm(entry["last"])
        if entry["lines"] != count:
            problems.append(f"{rel} has {count} lines, not {entry['lines']}")
        elif not (wanted == last or (len(wanted) >= audit_cite.MIN_QUOTE and wanted in last)):
            problems.append(f"{rel}: last does not match its last non-empty line")
    return problems


def dropped(doc: dict) -> tuple[dict[str, dict], list[dict]]:
    """Candidate id -> {reason, quote}, from `dropped` entries ({"id" or "ids", "reason", "quote"?}).

    An entry without ids or a reason is returned as rejected; its candidates stay unjudged."""
    dropped = doc.get("dropped", [])
    if not isinstance(dropped, list):
        raise FactoryError("invalid_report", "dropped must be a list")
    reasons, rejected = {}, []
    for index, item in enumerate(dropped, 1):
        item = item if isinstance(item, dict) else {}
        ids = [item["id"]] if "id" in item else item.get("ids")
        reason = item.get("reason")
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or not isinstance(reason, str) or not reason.strip():
            rejected.append({"dropped": index, "why": "a dropped entry needs id (or ids) and a reason"})
            continue
        reasons.update({i: {"reason": reason, "quote": item.get("quote")} for i in ids})
    return reasons, rejected


def candidate_fields(item: dict) -> dict:
    return {k: item[k] for k in ("path", "line", "rule", "confidence", "summary", "quote") if k in item}


def refused_drops(project: Path, candidates: list[dict], ids: list[str], kept: set[str],
                  dropped: dict[str, dict]) -> list[dict]:
    """Candidates (quoted, ids in the same order) whose drop needs a quoted reason that does not hold.

    Each stays a finding, marked with why its drop was refused."""
    refused, cache = [], {}
    for item, cid in zip(candidates, ids):
        if cid in kept or cid not in dropped or item["rule"] not in QUOTED_DROPS:
            continue
        why = drop_problem(project, item, dropped[cid]["quote"], cache)
        if why:
            refused.append({**candidate_fields(item), "id": cid, "candidate": cid, "drop_refused": why})
    return refused

"""Citation checks for `audit save`: every cited line must exist and hold the quoted text.

A model that reads files can cite a line that is not there. `check` refuses such a finding: the
file must exist in the project, a line above 0 must be in range, and the finding's `quote` must
appear on that exact line (whitespace collapsed): 8 characters or more, the whole line, or the
line's whole comment (`# exit`). Line 0 cites a whole file and takes no quote.
`attach_quotes` fills `quote` from the file for findings the kernel itself produced.
"""

from __future__ import annotations

import re
from pathlib import Path

from factory_cli import facts

MIN_QUOTE = 8
QUOTE_LIMIT = 160
NO_FILE_KINDS = ("setup", "harness")
COMMENT_MARK = re.compile(r"<!--|/\*|//|#|--|\A\s*\*")
COMMENT_END = re.compile(r"\s*(?:\*/|-->)\s*\Z")


def _norm(text: str) -> str:
    return " ".join(text.split())


def _lines(project: Path, rel: str, cache: dict) -> list[str] | None:
    if rel not in cache:
        text = facts.read_text(project / rel) if (project / rel).is_file() else None
        cache[rel] = None if text is None else [row.removesuffix("\r") for row in text.split("\n")]
    return cache[rel]


def _whole_comment(wanted: str, actual: str) -> bool:
    """The quote is the line's whole trailing comment, with or without its marker."""
    for mark in COMMENT_MARK.finditer(actual):
        tail = COMMENT_END.sub("", actual[mark.start():]).strip()
        body = COMMENT_END.sub("", actual[mark.end():]).strip()
        if body and wanted in (tail, body):
            return True
    return False


def problem(project: Path, kind: str, cite: dict, cache: dict) -> str | None:
    """Why one citation does not hold, or None."""
    rel, line, quote = cite["path"], cite["line"], cite.get("quote")
    if kind == "harness" and (line != 0 or quote):
        return "harness findings cite line 0 with no quote, so no setting value is copied"
    if line == 0:
        if kind in NO_FILE_KINDS or (project / rel).exists():
            return None
        return f"{rel} does not exist"
    lines = _lines(project, rel, cache)
    if lines is None:
        return f"{rel} is not a readable file in the project"
    if line > len(lines):
        return f"line {line} is past the end of {rel} ({len(lines)} lines)"
    if not lines[line - 1].strip() and not quote:
        return None
    if not isinstance(quote, str) or not quote.strip():
        return "needs a quote: the text of the cited line, or part of it"
    wanted, actual = _norm(quote), _norm(lines[line - 1])
    if wanted in actual and (len(wanted) >= MIN_QUOTE or wanted == actual or _whole_comment(wanted, actual)):
        return None
    if wanted in actual:
        return f"the quote for {rel}:{line} is too short; give {MIN_QUOTE} characters, the whole line or the whole comment"
    elsewhere = [n for n, text in enumerate(lines, 1) if wanted and wanted in _norm(text)]
    hint = f"; the quote is on line {elsewhere[0]}" if len(elsewhere) == 1 else ""
    return f"{rel}:{line} does not contain the quote{hint}"


def check(project: Path, kind: str, findings: list[dict]) -> list[str]:
    """One message per citation that does not hold, as 'finding N: problem'."""
    cache: dict = {}
    problems = []
    for index, item in enumerate(findings, 1):
        for cite in [item, *item.get("cites", [])]:
            why = problem(project, kind, cite, cache)
            if why:
                problems.append(f"finding {index}: {why}")
    return problems


def attach_quotes(project: Path, findings: list[dict]) -> list[dict]:
    """Add the cited line's text as `quote` to findings (and cites) that have a line and none."""
    cache: dict = {}
    for item in findings:
        for cite in [item, *item.get("cites", [])]:
            line = cite.get("line")
            if not isinstance(line, int) or line < 1 or "quote" in cite or not isinstance(cite.get("path"), str):
                continue
            lines = _lines(project, cite["path"], cache)
            if lines and line <= len(lines) and lines[line - 1].strip():
                cite["quote"] = lines[line - 1].strip()[:QUOTE_LIMIT]
    return findings

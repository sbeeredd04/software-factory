"""Noise comments (audit kind `comments`, C4), found without a model.

Three rules, each with a fixed keep list:

- `todo_no_ticket` (high): a TODO, FIXME, XXX or HACK with no ticket reference (`#12`, `ABC-12`,
  a URL, or an id under `.factory/tickets/`).
- `bare_suppression` (high): a lint or type suppression with no reason after it (`# noqa`,
  `# type: ignore`, `# pylint: disable`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`,
  `//nolint`). A reason is text after ` -- `, a second comment, or a `because`.
- `restates_code` (medium): a whole-line comment whose words are, three in four or more, the
  words of the code line below it, and that holds no why-word (because, otherwise, workaround ...).

Kept always: shebangs, encoding lines, licence and copyright headers, tool directives
(`# fmt:`, `# pragma:`, `# isort:`, `//go:`, `// +build`, `/// <reference`), docstrings.
Python is read with `tokenize`; JavaScript, TypeScript, Go, Rust, Java, C and shell with a
line scanner that skips quoted strings. Other languages are not scanned.
"""

from __future__ import annotations

import io
import re
import tokenize
from pathlib import Path

SLASH = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".cs", ".kt", ".swift"}
HASH = {".sh", ".rb"}
TODO = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
TICKET = re.compile(r"#\d+|\b[A-Z][A-Z0-9]+-\d+\b|https?://")
SUPPRESS = re.compile(
    r"(noqa(?::\s*[A-Z0-9, ]+)?|type:\s*ignore(?:\[[^\]]*\])?|pylint:\s*disable=[\w,-]+|"
    r"eslint-disable(?:-next-line|-line)?(?:\s+[\w/@,-]+(?:\s*,\s*[\w/@-]+)*)?|@ts-ignore|@ts-expect-error|nolint(?::[\w,]+)?)"
)
KEEP = re.compile(r"\A(?:!|\s*-\*-|\s*(?:fmt|pragma|isort|mypy|pyright):|go:|\s*\+build|/\s*<reference|\s*SPDX)", re.I)
LICENCE = re.compile(r"licen[cs]e|copyright|SPDX-License", re.I)
WHY = {"because", "since", "otherwise", "workaround", "avoid", "why", "note", "must", "ensure", "unless", "until",
       "hack", "bug", "see", "keep", "needed", "required", "careful", "warning", "order", "expected", "intentionally",
       "so", "slow", "fast", "faster", "cache", "cold", "retry", "deliberately", "matches", "mirrors"}
STOP = {"the", "a", "an", "to", "of", "and", "or", "is", "it", "in", "on", "for", "this", "that", "with", "from",
        "by", "as", "be", "we", "our", "here", "then", "now", "into", "its", "at"}
SYNONYMS = {"loop": {"for", "while"}, "iterate": {"for"}, "check": {"if"}, "increment": {"+="},
            "initialize": {"init"}, "initialise": {"init"}, "define": {"def", "function"}, "call": set()}


def _ticket_ids(project: Path) -> set[str]:
    folder = project / ".factory" / "tickets"
    return {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()


def _words(text: str) -> list[str]:
    return [w.rstrip("s") or w for w in re.findall(r"[a-z]{2,}", text.lower()) if w not in STOP]


def _code_words(line: str) -> set[str]:
    words: set[str] = set()
    for ident in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", line):
        for part in re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", ident).lower().split("_"):
            if part:
                words.add(part.rstrip("s") or part)
    if "+=" in line:
        words.add("+=")
    return words


def restates(comment: str, code: str) -> bool:
    words = _words(comment)
    if len(words) < 2 or len(words) > 12 or WHY.intersection(re.findall(r"[a-z]+", comment.lower())):
        return False
    have = _code_words(code)
    hits = sum(1 for w in words if w in have or SYNONYMS.get(w, set()) & have)
    return hits / len(words) >= 0.75


def _suppression_bare(body: str) -> bool:
    match = SUPPRESS.search(body)
    if not match:
        return False
    rest = body[match.end():].strip(" -#/:")
    return len(re.findall(r"[A-Za-z]{2,}", rest)) < 2


def judge(text: str, code_below: str | None, whole_line: bool, tickets: set[str], header: bool) -> tuple[str, str] | None:
    """(rule, confidence) for one comment body (marker stripped), or None to keep it."""
    body = text.strip()
    if not body or KEEP.match(body) or (header and LICENCE.search(body)):
        return None
    if TODO.search(body):
        if TICKET.search(body) or any(t in body for t in tickets):
            return None
        return ("todo_no_ticket", "high")
    if SUPPRESS.search(body):
        return ("bare_suppression", "high") if _suppression_bare(body) else None
    if whole_line and code_below is not None and restates(body, code_below):
        return ("restates_code", "medium")
    return None


def _python_comments(text: str) -> list[tuple[int, str, bool]]:
    found = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                whole = not tok.line[: tok.start[1]].strip()
                found.append((tok.start[0], tok.string[1:], whole))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return found
    return found


def _line_comment(line: str, marker: str) -> int | None:
    """Index of the comment marker outside quotes, or None."""
    quote = None
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if char == "\\":
                index += 2
                continue
            if char == quote:
                quote = None
        elif char in "\"'`":
            quote = char
        elif line.startswith(marker, index):
            return index
        index += 1
    return None


def _scanned_comments(text: str, marker: str) -> list[tuple[int, str, bool]]:
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        at = _line_comment(line, marker)
        if at is not None:
            body = line[at + len(marker):].lstrip("/") if marker == "//" else line[at + 1:]
            found.append((number, body, not line[:at].strip()))
    return found


def _next_code(lines: list[str], number: int, marker: str) -> str | None:
    for line in lines[number:]:
        stripped = line.strip()
        if not stripped:
            return None
        if not stripped.startswith(marker):
            return stripped
    return None


def scan_file(rel: str, text: str, tickets: set[str]) -> list[dict]:
    suffix = Path(rel).suffix.lower()
    if suffix == ".py":
        comments, marker = _python_comments(text), "#"
    elif suffix in SLASH:
        comments, marker = _scanned_comments(text, "//"), "//"
    elif suffix in HASH:
        comments, marker = _scanned_comments(text, "#"), "#"
    else:
        return []
    lines = text.splitlines()
    first_code = next((i for i, l in enumerate(lines, 1) if l.strip() and not l.strip().startswith(marker)), len(lines) + 1)
    findings = []
    for number, body, whole in comments:
        below = _next_code(lines, number, marker) if whole else None
        verdict = judge(body, below, whole, tickets, header=number < first_code)
        if verdict:
            findings.append({"path": rel, "line": number, "rule": verdict[0], "confidence": verdict[1],
                             "summary": body.strip()[:160]})
    return findings


def collect(project: Path, files: list[str]) -> list[dict]:
    tickets = _ticket_ids(project)
    findings = []
    for rel in files:
        if rel.startswith(".factory/"):
            continue
        try:
            text = (project / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        findings.extend(scan_file(rel, text, tickets))
    return findings

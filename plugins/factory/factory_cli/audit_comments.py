"""Greppable comment problems (audit kind `comments`), enumerated without a model.

Every match is a candidate the audit skill must judge; the reading-required classes (restated
code, commented-out code, stale comments) are left to the model reading the files.

- `todo_no_ticket` (high): a TODO, FIXME, XXX or HACK with no ticket reference (`#12`, `ABC-12`,
  a URL, or an id under `.factory/tickets/`).
- `bare_suppression` (high): a lint or type suppression (`# noqa`, `# type: ignore`,
  `# pyright: ignore`, `# pylint: disable`, `# nosec`, `eslint-disable`, `@ts-ignore`,
  `@ts-expect-error`, `@ts-nocheck`, `//nolint`, `rubocop:disable`) with no reason and no code.
- `code_only_suppression` (medium): a suppression whose only reason is an error code
  (`# noqa: E402`, `# type: ignore[attr-defined]`, `eslint-disable-next-line no-console`).
  Not reported when the config key `audit.code_is_reason` is true.

A reason is two or more words after the suppression (`-- reason` included) or a prose comment
on the line above. Python is read with `tokenize`, so strings and docstrings are never
comments; JavaScript, TypeScript, Go, Rust, Java and C with a scanner that skips quoted strings
and reads `//`, `/* */` and JSX `{/* */}` comments (JSDoc only for TODOs); shell and Ruby `#`.
"""

from __future__ import annotations

import io
import re
import tokenize
from pathlib import Path

SLASH = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".cs", ".kt", ".swift"}
HASH = {".sh", ".bash", ".rb"}
TODO = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b|\A\s*(?i:todo|fixme)\b\s*[:(-]")
TICKET = re.compile(r"#\d+|\b[A-Z][A-Z0-9]+-\d+\b|https?://")
SUPPRESS = re.compile(
    r"\bnoqa\b(?P<a>:\s*[A-Z]+[0-9]+(?:\s*,\s*[A-Z]+[0-9]+)*)?|(?:type|pyright):\s*ignore(?P<b>\[[^\]]*\])?|"
    r"pylint:\s*disable(?P<c>=[\w,-]+)?|\bnosec\b(?P<d>\s+B\d+(?:\s*,\s*B\d+)*)?|"
    r"eslint-disable(?:-next-line|-line)?(?P<e>[ \t]+[\w/@-]+(?:\s*,\s*[\w/@-]+)*)?|"
    r"@ts-(?:ignore|expect-error|nocheck)\b|\bnolint\b(?P<f>:[\w,]+)?|rubocop:disable(?P<g>\s+[\w/,]+)?"
)
KEEP = re.compile(r"\A(?:!|\s*-\*-|\s*(?:fmt|pragma|isort|mypy):|go:|\s*\+build|/\s*<reference|\s*SPDX)", re.I)
LICENCE = re.compile(r"licen[cs]e|copyright|SPDX-License|all rights reserved", re.I)


def _ticket_ids(project: Path) -> set[str]:
    folder = project / ".factory" / "tickets"
    return {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()


def suppression(body: str, reason_above: bool) -> str | None:
    """'bare', 'code' (only an error code) or None (no suppression, or one with a reason)."""
    match = SUPPRESS.search(body)
    if not match or reason_above:
        return None
    rest = body[match.end():].strip(" -#/:*{}")
    if len(re.findall(r"[A-Za-z]{2,}", rest)) >= 2:
        return None
    return "code" if any(match.groupdict().values()) else "bare"


def judge(text: str, tickets: set[str], header: bool, reason_above: bool = False,
          code_is_reason: bool = False) -> tuple[str, str] | None:
    """(rule, confidence) for one comment body (marker stripped), or None."""
    body = text.strip()
    if not body or (header and LICENCE.search(body)):
        return None
    kind = suppression(body, reason_above)
    if kind == "bare":
        return ("bare_suppression", "high")
    if kind == "code":
        return None if code_is_reason else ("code_only_suppression", "medium")
    if SUPPRESS.search(body) or KEEP.match(body):
        return None
    if TODO.search(body) and not (TICKET.search(body) or any(t in body for t in tickets)):
        return ("todo_no_ticket", "high")
    return None


def _python_comments(text: str) -> list[dict]:
    found = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                found.append({"line": tok.start[0], "body": tok.string[1:], "whole": not tok.line[: tok.start[1]].strip(),
                              "doc": False})
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return found
    return found


def _quote_end(line: str, index: int) -> int:
    quote = line[index]
    index += 1
    while index < len(line):
        if line[index] == "\\":
            index += 2
            continue
        if line[index] == quote:
            return index + 1
        index += 1
    return len(line)


def _hash_comments(text: str) -> list[dict]:
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        index = 0
        while index < len(line):
            if line[index] in "\"'":
                index = _quote_end(line, index)
            elif line[index] == "#":
                found.append({"line": number, "body": line[index + 1:], "whole": not line[:index].strip(), "doc": False})
                break
            else:
                index += 1
    return found


def _slash_comments(text: str) -> list[dict]:
    """Line, block and JSX comments; one entry per physical line a comment covers."""
    found: list[dict] = []
    block: dict | None = None
    for number, line in enumerate(text.splitlines(), 1):
        index = 0
        if block is not None:
            end = line.find("*/")
            piece = line if end < 0 else line[:end]
            found.append({"line": number, "body": re.sub(r"\A\s*\*(?!/)", "", piece), "whole": True, "doc": block["doc"]})
            if end < 0:
                continue
            block, index = None, end + 2
        while index < len(line):
            char = line[index]
            if char in "\"'`":
                index = _quote_end(line, index)
            elif line.startswith("//", index):
                found.append({"line": number, "body": line[index + 2:].lstrip("/"), "doc": False,
                              "whole": not line[:index].strip()})
                break
            elif line.startswith("/*", index):
                doc = line.startswith("/**", index) and not line.startswith("/**/", index)
                start = index + (3 if doc else 2)
                end = line.find("*/", start)
                whole = line[:index].strip() in ("", "{")
                found.append({"line": number, "body": line[start:] if end < 0 else line[start:end], "whole": whole, "doc": doc})
                if end < 0:
                    block = {"doc": doc}
                    break
                index = end + 2
            else:
                index += 1
    return found


def _prose(body: str) -> bool:
    return len(re.findall(r"[A-Za-z]{2,}", body)) >= 3 and not SUPPRESS.search(body) and not TODO.search(body)


def scan_file(rel: str, text: str, tickets: set[str], code_is_reason: bool = False) -> list[dict]:
    suffix = Path(rel).suffix.lower()
    if suffix == ".py":
        comments = _python_comments(text)
    elif suffix in SLASH:
        comments = _slash_comments(text)
    elif suffix in HASH:
        comments = _hash_comments(text)
    else:
        return []
    lines = text.splitlines()
    whole_lines = {c["line"] for c in comments if c["whole"]}
    first_code = next((i for i in range(1, len(lines) + 1) if lines[i - 1].strip() and i not in whole_lines), len(lines) + 1)
    by_line = {c["line"]: c for c in comments if c["whole"]}
    findings = []
    for item in comments:
        number, body = item["line"], item["body"]
        if item["doc"] and not TODO.search(body):
            continue
        above = by_line.get(number - 1)
        verdict = judge(body, tickets, header=number < first_code,
                        reason_above=above is not None and _prose(above["body"]), code_is_reason=code_is_reason)
        if verdict:
            findings.append({"path": rel, "line": number, "rule": verdict[0], "confidence": verdict[1],
                             "summary": body.strip()[:160]})
    return findings


def collect(project: Path, files: list[str], code_is_reason: bool = False) -> list[dict]:
    tickets = _ticket_ids(project)
    findings = []
    for rel in files:
        if rel.startswith(".factory/"):
            continue
        try:
            text = (project / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        findings.extend(scan_file(rel, text, tickets, code_is_reason))
    return findings

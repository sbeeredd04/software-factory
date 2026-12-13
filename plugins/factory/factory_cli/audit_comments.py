"""Noise comments (audit kind `comments`, C4), found without a model.

Rules, each with a fixed keep list:

- `todo_no_ticket` (high): a TODO, FIXME, XXX or HACK with no ticket reference (`#12`, `ABC-12`,
  a URL, or an id under `.factory/tickets/`).
- `bare_suppression` (high): a lint or type suppression with no reason (`# noqa`, `# type: ignore`,
  `# pylint: disable`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `//nolint`). A reason is
  two or more words after it, an error code in `type: ignore[code]`, or a prose comment on the line above.
- `commented_code` (medium): a run of comment lines that parses as code in the file's language
  (Python with `ast`; JavaScript, TypeScript and other C-like languages by statement shape). One
  finding per run, at its first code line. Runs that introduce an example (`Example:`, `e.g.`,
  `>>>`) are kept.
- `restates_code` (medium): a short standalone comment that names what the next code line does:
  an imperative verb (loop, parse, sort, return, ...) whose code form is on that line, with at most
  one object word the line does not name; or three in four of its words are the line's words.
  A comment with a why-word (because, otherwise, workaround, unless, ...) is kept.

Kept always: shebangs, encoding lines, licence and copyright headers, tool directives
(`# fmt:`, `# pragma:`, `# isort:`, `//go:`, `// +build`, `/// <reference`), docstrings and JSDoc
blocks (`/** ... */`, scanned for TODOs only). Python is read with `tokenize`; JavaScript,
TypeScript, Go, Rust, Java and C with a scanner that skips quoted strings and reads `//`, `/* */`
and JSX `{/* */}` comments; shell and Ruby `#` comments get the first two rules and restatement.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

from factory_cli.audit_verbs import VERBS

SLASH = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".cs", ".kt", ".swift"}
HASH = {".sh", ".rb"}
TODO = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b|\A\s*(?i:todo|fixme)\b\s*[:(-]")
TICKET = re.compile(r"#\d+|\b[A-Z][A-Z0-9]+-\d+\b|https?://")
SUPPRESS = re.compile(
    r"(noqa(?::\s*[A-Z0-9, ]+)?|type:\s*ignore(?:\[[^\]]*\])?|pylint:\s*disable=[\w,-]+|"
    r"eslint-disable(?:-next-line|-line)?(?:\s+[\w/@-]+(?:\s*,\s*[\w/@-]+)*)?|@ts-ignore|@ts-expect-error|nolint(?::[\w,]+)?)"
)
KEEP = re.compile(r"\A(?:!|\s*-\*-|\s*(?:fmt|pragma|isort|mypy|pyright):|go:|\s*\+build|/\s*<reference|\s*SPDX)", re.I)
LICENCE = re.compile(r"licen[cs]e|copyright|SPDX-License|all rights reserved", re.I)
EXAMPLE = re.compile(r"\b(?:example|usage|e\.g\.|for instance|such as|like this)\b|\A\s*>>>", re.I)
WHY = {"because", "since", "otherwise", "workaround", "avoid", "why", "note", "must", "ensure", "unless", "hack",
       "bug", "see", "careful", "warning", "intentionally", "deliberately", "instead", "so", "needed", "required",
       "never", "cannot", "can't", "don't", "lest", "assume", "assumes", "safe", "unsafe", "prevent", "prevents"}
STOP = {"the", "a", "an", "to", "of", "and", "or", "is", "it", "in", "on", "for", "this", "that", "with", "from",
        "by", "as", "be", "we", "our", "here", "then", "now", "into", "its", "at", "first", "just", "next"}
FILLER = STOP | {"over", "through", "each", "every", "all", "value", "values", "item", "items", "result", "results",
                 "data", "them", "new", "one", "given", "current", "up", "out", "down", "back", "list", "array"}
JS_CODE = [re.compile(p) for p in (
    r"\A(?:export\s+)?(?:const|let|var)\s+[\w$\[{][^=]*=",
    r"\A(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s*[\w$]*\s*\(",
    r"\A(?:export\s+(?:default\s+)?)?class\s+[A-Z][\w$]*\s*(?:extends\s+[\w$.]+\s*)?\{",
    r"\A(?:await\s+|return\s+|new\s+)?[\w$]+(?:\??\.[\w$]+|\[[^\]]*\])*\s*\(.*\)\s*[;,{]?\s*\Z",
    r"\A\.[\w$]+\(",
    r"\A[\w$]+(?:\.[\w$]+|\[[^\]]*\])+\s*(?:[-+*/|&]|\?\?)?=\s*[^=].*\Z",
    r"\A[\w$]+\s*(?:[-+*/]?=)\s*[^=].*;\s*\Z",
    r"\A(?:if|for|while|switch|catch)\s*\(.*\)\s*\{?\s*\Z",
    r"\A(?:\}\s*)?(?:else|try|finally)\b\s*(?:if\s*\(.*\))?\s*\{\s*\Z",
    r"\A(?:return|throw|break|continue)\b.*;\s*\Z",
    r"\A\}+\s*(?:\)|\]|;|,)*\s*\Z",
    r"\Aimport\s+(?:.+\s+from\s+)?['\"][^'\"]+['\"];?\s*\Z",
    r"\Aexport\s+(?:default\s+|\{)",
    r"\Amodule\.exports\b|\A(?:const|let|var)\s+.*=\s*require\(",
    r"\A</?[A-Za-z][\w.]*(?:\s[^>]*)?/?>",
    r"\Acase\s+.+:\s*\Z|\Adefault:\s*\Z",
)]


def _ticket_ids(project: Path) -> set[str]:
    folder = project / ".factory" / "tickets"
    return {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()


def _stem(word: str) -> str:
    for suffix, keep in (("ies", "y"), ("ing", ""), ("es", ""), ("s", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            base = word[: -len(suffix)] + keep
            return base
    return word


def _verb(word: str) -> str | None:
    for form in (word, _stem(word), _stem(word) + "e", word.rstrip("s")):
        if form in VERBS:
            return form
    return None


def _code_words(line: str) -> set[str]:
    words: set[str] = set(re.findall(r"\b\d+\b", line))
    for ident in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", line):
        words.add(ident.lower())
        for part in re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", ident).lower().split("_"):
            if part:
                words.add(part)
                words.add(_stem(part))
    return words


def _named(word: str, have: set[str]) -> bool:
    word = _stem(word)
    return any(word == w or (len(word) >= 3 and len(w) >= 3 and (w.startswith(word) or word.startswith(w))) for w in have)


def _verb_restates(words: list[str], code: str) -> bool:
    verb = _verb(words[0])
    if verb is None:
        return False
    have = _code_words(code)
    lowered = code.lower()
    if not any((form in have) if form.isalnum() else (form in lowered) for form in VERBS[verb]):
        return False
    objects = [w for w in words[1:] if w not in FILLER]
    unmatched = sum(1 for w in objects if not _named(w, have))
    by_word = any(form in have for form in VERBS[verb] if form.isalnum())
    return len(objects) <= 4 and (unmatched <= 1 or (by_word and unmatched <= 2 and len(objects) <= 3))


def restates(comment: str, code: str) -> bool:
    raw = re.findall(r"[a-z][a-z']*|\d+", comment.lower())
    if not raw or WHY.intersection(raw) or comment.rstrip().endswith("?"):
        return False
    words = [w for w in raw if w not in STOP or w.isdigit()]
    if not words or len(words) > 7:
        return False
    if _verb_restates(words, code):
        return True
    words = [w for w in words if len(w) > 1]
    if len(words) < 2:
        return False
    have = _code_words(code)
    return sum(1 for w in words if _named(w, have)) / len(words) >= 0.75


def _suppression_bare(body: str, reason_above: bool) -> bool:
    match = SUPPRESS.search(body)
    if not match:
        return False
    if reason_above or re.match(r"type:\s*ignore\[[\w-]+(?:\s*,\s*[\w-]+)*\]", match.group(0)):
        return False
    rest = body[match.end():].strip(" -#/:*{}")
    return len(re.findall(r"[A-Za-z]{2,}", rest)) < 2


def judge(text: str, code_below: str | None, standalone: bool, tickets: set[str], header: bool,
          reason_above: bool = False) -> tuple[str, str] | None:
    """(rule, confidence) for one comment body (marker stripped), or None to keep it."""
    body = text.strip()
    if not body or KEEP.match(body) or (header and LICENCE.search(body)):
        return None
    if TODO.search(body):
        if TICKET.search(body) or any(t in body for t in tickets):
            return None
        return ("todo_no_ticket", "high")
    if SUPPRESS.search(body):
        return ("bare_suppression", "high") if _suppression_bare(body, reason_above) else None
    if standalone and code_below is not None and restates(body, code_below):
        return ("restates_code", "medium")
    return None


def python_code(line: str) -> bool:
    """True when one comment line is a Python statement, not prose that happens to parse."""
    text = line.strip()
    if not text or text.startswith(">>>"):
        return False
    try:
        tree = ast.parse(text + ("\n    pass" if text.endswith(":") else ""))
    except (SyntaxError, ValueError):
        return False
    if not tree.body:
        return False
    for node in tree.body:
        if isinstance(node, ast.Expr) and not isinstance(node.value, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom)):
            return False
        if isinstance(node, (ast.AnnAssign, ast.Pass, ast.Break, ast.Continue, ast.Global, ast.Nonlocal)):
            return False
        if isinstance(node, (ast.Return, ast.Raise, ast.Assert, ast.Delete)) and not re.search(r"[()\[\]=.'\"]", text):
            return False
        if isinstance(node, (ast.If, ast.While)) and isinstance(node.test, (ast.Name, ast.Constant)):
            return False
    return True


def slash_code(line: str) -> bool:
    text = line.strip()
    return bool(text) and any(p.match(text) for p in JS_CODE)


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


def _runs(comments: list[dict]) -> list[list[dict]]:
    """Consecutive whole-line comments, grouped."""
    runs: list[list[dict]] = []
    for item in comments:
        if not item["whole"]:
            continue
        if runs and runs[-1][-1]["line"] == item["line"] - 1:
            runs[-1].append(item)
        else:
            runs.append([item])
    return runs


def _commented_code(runs: list[list[dict]], is_code, flagged: set[int]) -> list[tuple[int, int, set[int]]]:
    hits = []
    for run in runs:
        if any(item["doc"] or LICENCE.search(item["body"]) for item in run):
            continue
        before_example = []
        for item in run:
            if EXAMPLE.search(item["body"]):
                break
            before_example.append(item)
        code = [item["line"] for item in before_example if item["line"] not in flagged
                and not KEEP.match(item["body"].strip()) and is_code(item["body"])]
        if code:
            lead = [item for item in run if item["line"] < code[0]]
            start = run[0]["line"] if lead and all(not item["body"].strip() for item in lead) else code[0]
            hits.append((start, len(code), {item["line"] for item in before_example}))
    return hits


def _next_code(lines: list[str], number: int, comment_lines: set[int]) -> str | None:
    for index in range(number, len(lines)):
        stripped = lines[index].strip()
        if not stripped:
            return None
        if index + 1 not in comment_lines:
            return stripped
    return None


def _prose(body: str) -> bool:
    return len(re.findall(r"[A-Za-z]{2,}", body)) >= 3 and not SUPPRESS.search(body) and not TODO.search(body)


def scan_file(rel: str, text: str, tickets: set[str]) -> list[dict]:
    suffix = Path(rel).suffix.lower()
    if suffix == ".py":
        comments, is_code = _python_comments(text), python_code
    elif suffix in SLASH:
        comments, is_code = _slash_comments(text), slash_code
    elif suffix in HASH:
        comments, is_code = _hash_comments(text), None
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
        standalone = item["whole"] and number + 1 not in whole_lines and (
            above is None or (is_code is not None and is_code(above["body"])))
        below = _next_code(lines, number, whole_lines) if item["whole"] else None
        if is_code is not None and is_code(body):
            standalone = False
        verdict = judge(body, below, standalone, tickets, header=number < first_code,
                        reason_above=above is not None and _prose(above["body"]))
        if verdict:
            findings.append({"path": rel, "line": number, "rule": verdict[0], "confidence": verdict[1],
                             "summary": body.strip()[:160]})
    if is_code is not None:
        flagged = {f["line"] for f in findings if f["rule"] != "restates_code"}
        for number, count, covered in _commented_code(_runs(comments), is_code, flagged):
            findings = [f for f in findings if not (f["rule"] == "restates_code" and f["line"] in covered)]
            findings.append({"path": rel, "line": number, "rule": "commented_code", "confidence": "medium",
                             "summary": f"{count} commented-out code line(s) from line {number}"})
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

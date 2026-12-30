"""Which rows of a source file hold executable code, for the planted-break mutator (pending director sign-off).

A row inside a multi-line string (a docstring, or an assigned block such as an Ansible module's
DOCUMENTATION), a bare string statement, a block comment or an `if TYPE_CHECKING:` block is not
code. A trailing comment is cut off so that an operator never changes it (H45).
"""

from __future__ import annotations

import io
import re
import tokenize

_TYPE_CHECKING = re.compile(r"(\s*)(?:el)?if\s+(?:typing\.|t\.)?TYPE_CHECKING\s*:")
_FSTRING = (getattr(tokenize, "FSTRING_START", None), getattr(tokenize, "FSTRING_END", None))
_LAYOUT = {tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING}


def layout(text: str, py: bool, rust: bool = False) -> tuple[set[int], dict[int, int]] | None:
    """(rows that hold no executable code, {row: column a comment starts}); None if Python does not tokenize."""
    if not py:
        return _c_layout(text, rust)
    found = _python_layout(text)
    if found is None:
        return None
    skip, cut = found
    return skip | _guarded(text.split("\n")), cut


def _python_layout(text: str) -> tuple[set[int], dict[int, int]] | None:
    """(rows that hold no executable code, {row: column a comment starts}); None if it does not tokenize.

    A row inside a multi-line string (a docstring, or an assigned block such as an Ansible module's DOCUMENTATION)
    or holding a bare string statement is not code; a comment is cut off before an operator runs.
    """
    try:
        tokens = [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type != tokenize.ENCODING]
    except (tokenize.TokenError, SyntaxError):
        return None
    skip: set[int] = set()
    cut: dict[int, int] = {}
    opened: list[int] = []
    for index, token in enumerate(tokens):
        row, end = token.start[0], token.end[0]
        if token.type == tokenize.COMMENT:
            cut[row] = token.start[1]
        elif token.type == _FSTRING[0]:
            opened.append(row)
        elif token.type == _FSTRING[1] and opened:
            start = opened.pop()
            if end > start:
                skip.update(range(start, end + 1))
        elif token.type == tokenize.STRING:
            before = next((t for t in reversed(tokens[:index]) if t.type not in (tokenize.NL, tokenize.COMMENT)), None)
            after = next((t for t in tokens[index + 1:] if t.type != tokenize.COMMENT), None)
            alone = (before is None or before.type in _LAYOUT) and (after is None or after.type in (tokenize.NEWLINE, tokenize.ENDMARKER))
            if end > row or alone:
                skip.update(range(row, end + 1))
    return skip, cut


def _c_layout(text: str, rust: bool) -> tuple[set[int], dict[int, int]]:
    """The same for // and /* */ comments and `raw` strings (JS template literals, Go raw strings)."""
    skip: set[int] = set()
    cut: dict[int, int] = {}
    state = None
    for row, line in enumerate(text.split("\n"), 1):
        if state:
            skip.add(row)
        i, quote = 0, None
        while i < len(line):
            char, two = line[i], line[i:i + 2]
            if state == "block":
                state, i = (None, i + 2) if two == "*/" else (state, i + 1)
            elif state == "raw":
                state, i = (None, i + 1) if char == "`" else (state, i + (2 if char == "\\" else 1))
            elif quote:
                quote, i = (None, i + 1) if char == quote else (quote, i + (2 if char == "\\" else 1))
            elif two == "//":
                cut[row] = i
                break
            elif two == "/*":
                state, i = "block", i + 2
            elif char == "`" and not rust:
                state, i = "raw", i + 1
            else:
                quote = char if char == '"' or (char == "'" and not rust) else None
                i += 1
        if state:
            skip.add(row)
    return skip, cut


def _guarded(lines: list[str]) -> set[int]:
    """Rows of an `if TYPE_CHECKING:` block: imports for the type checker, never run by a test."""
    skip, indent = set(), None
    for row, line in enumerate(lines, 1):
        if indent is not None:
            if not line.strip() or len(line) - len(line.lstrip()) > indent:
                skip.add(row)
                continue
            indent = None
        match = _TYPE_CHECKING.match(line)
        if match:
            skip.add(row)
            indent = len(match.group(1))
    return skip

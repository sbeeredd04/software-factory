"""Decide whether git would ignore a path, following the rules in gitignore(5)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

_NEVER = re.compile(r"(?!)")
_POSIX_CLASSES = {
    "alnum": r"a-zA-Z0-9", "alpha": r"a-zA-Z", "blank": r" \t", "cntrl": r"\x00-\x1f\x7f",
    "digit": r"0-9", "graph": r"!-~", "lower": r"a-z", "print": r" -~",
    "punct": r"!-/:-@\[-\x60{-~", "space": r" \t\n\r\f\v", "upper": r"A-Z", "xdigit": r"0-9a-fA-F",
}


@dataclass(frozen=True)
class Rule:
    regex: re.Pattern
    negated: bool
    dir_only: bool
    basename_only: bool


def _trim_trailing_spaces(line: str) -> str:
    end = len(line)
    while end > 0 and line[end - 1] == " ":
        backslashes = 0
        i = end - 2
        while i >= 0 and line[i] == "\\":
            backslashes += 1
            i -= 1
        if backslashes % 2 == 1:
            break
        end -= 1
    return line[:end]


def _class_to_regex(pattern: str, i: int) -> tuple[str | None, int]:
    """Translate a [...] class starting at pattern[i] == '['. Returns (regex, next index) or (None, _)."""
    j = i + 1
    negate = False
    if j < len(pattern) and pattern[j] in "!^":
        negate = True
        j += 1
    items: list[str] = []
    first = True
    while j < len(pattern):
        ch = pattern[j]
        if ch == "]" and not first:
            body = "".join(items) or r"\x00-\x00"
            return (f"[^/{body}]" if negate else f"(?!/)[{body}]"), j + 1
        first = False
        if ch == "[" and pattern.startswith("[:", j):
            end = pattern.find(":]", j + 2)
            if end != -1:
                name = pattern[j + 2:end]
                if name not in _POSIX_CLASSES:
                    return None, j
                items.append(_POSIX_CLASSES[name])
                j = end + 2
                continue
        if ch == "\\":
            j += 1
            if j >= len(pattern):
                return None, j
            ch = pattern[j]
        if j + 2 < len(pattern) and pattern[j + 1] == "-" and pattern[j + 2] != "]":
            hi_index = j + 2
            hi = pattern[hi_index]
            if hi == "\\":
                hi_index += 1
                if hi_index >= len(pattern):
                    return None, hi_index
                hi = pattern[hi_index]
            if ord(hi) >= ord(ch):
                items.append(f"{re.escape(ch)}-{re.escape(hi)}")
            j = hi_index + 1
            continue
        items.append(re.escape(ch))
        j += 1
    return None, j


def _wildmatch_regex(pattern: str) -> re.Pattern:
    """git's wildmatch with WM_PATHNAME, translated to an anchored regex."""
    out: list[str] = []
    i, n = 0, len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            j = i
            while j < n and pattern[j] == "*":
                j += 1
            double = j - i >= 2
            at_start = i == 0 or pattern[i - 1] == "/"
            if double and at_start and (j == n or pattern[j] == "/"):
                if j == n:
                    out.append(".*")
                    i = j
                else:
                    out.append("(?:.*/)?")
                    i = j + 1
                continue
            out.append("[^/]*")
            i = j
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            regex, nxt = _class_to_regex(pattern, i)
            if regex is None:
                return _NEVER
            out.append(regex)
            i = nxt
        elif ch == "\\":
            if i + 1 >= n:
                return _NEVER
            out.append(re.escape(pattern[i + 1]))
            i += 2
        else:
            out.append(re.escape(ch))
            i += 1
    return re.compile("".join(out) + r"\Z", re.DOTALL)


def _parse_line(line: str) -> Rule | None:
    line = _trim_trailing_spaces(line)
    if not line or line.startswith("#"):
        return None
    negated = line.startswith("!")
    if negated:
        line = line[1:]
    dir_only = line.endswith("/")
    if dir_only:
        line = line[:-1]
    if not line:
        return None
    basename_only = "/" not in line
    if line.startswith("/"):
        line = line[1:]
    return Rule(_wildmatch_regex(line), negated, dir_only, basename_only)


@lru_cache(maxsize=256)
def _parse(gitignore_text: str) -> tuple[Rule, ...]:
    rules = (_parse_line(line) for line in gitignore_text.split("\n"))
    return tuple(rule for rule in rules if rule is not None)


def _excluded(rules: tuple[Rule, ...], path: str, is_dir: bool) -> bool:
    basename = path.rsplit("/", 1)[-1]
    for rule in reversed(rules):
        if rule.dir_only and not is_dir:
            continue
        subject = basename if rule.basename_only else path
        if rule.regex.match(subject):
            return not rule.negated
    return False


def is_ignored(gitignore_text: str, path: str, is_dir: bool = False) -> bool:
    """True when git would ignore path, given one root .gitignore holding gitignore_text."""
    rules = _parse(gitignore_text)
    parts = [p for p in path.strip("/").split("/") if p]
    for depth in range(1, len(parts) + 1):
        prefix = "/".join(parts[:depth])
        if _excluded(rules, prefix, is_dir or depth < len(parts)):
            return True
    return False

#!/usr/bin/env python3
"""H41 mutator: planted breaks in the code a model.patch adds.

Usage: python3 mutate.py <model.patch> <outdir>

Writes outdir/mNN.patch (model.patch with exactly one + line altered) and
outdir/mutants.tsv (id, file, op, before, after). Rules are fixed in HYPOTHESIS.md.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

K = 6
TEST_FILE = re.compile(r"(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go))$|(^|/)tests?/.*\.py$")
DATA_DIR = re.compile(r"(^|/)(testdata|fixtures)/")
SKIP_PREFIX = ("//", "#", "import ", "import(", "package ", "from ", "def ", "async def ", "class ", "func ")
INT_RE = re.compile(r"(?<![\w.])(\d+)(?![\w.])")


@dataclass(frozen=True)
class Mutant:
    index: int  # line index in the patch
    file: str
    op: str
    before: str
    after: str


def eligible_file(path: str) -> bool:
    if not path.endswith((".go", ".py")):
        return False
    return not TEST_FILE.search(path) and not DATA_DIR.search(path)


def added_lines(patch_lines: list[str]) -> list[tuple[int, str, str]]:
    """(patch line index, file, content without the +) for every added line in a hunk."""
    out, current, in_hunk = [], None, False
    for i, raw in enumerate(patch_lines):
        line = raw.rstrip("\r\n")
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/\S+ b/(\S+)", line)
            current, in_hunk = (m.group(1) if m else None), False
        elif line.startswith("@@ "):
            in_hunk = True
        elif in_hunk and line.startswith("+") and current:
            out.append((i, current, line[1:]))
    return out


def in_string(line: str, idx: int) -> bool:
    """True when idx falls inside a "...", '...' or backtick literal (escapes honoured)."""
    quote, i = None, 0
    while i < idx:
        c = line[i]
        if quote:
            if c == "\\" and quote != "`":
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "\"'`":
            quote = c
        i += 1
    return quote is not None


def first_token(line: str, tokens: dict[str, str]) -> tuple[int, str, str] | None:
    best = None
    for old, new in tokens.items():
        start = 0
        while (j := line.find(old, start)) != -1:
            if not in_string(line, j):
                if best is None or j < best[0]:
                    best = (j, old, new)
                break
            start = j + 1
    return best


def swap_at(line: str, hit: tuple[int, str, str] | None) -> str | None:
    if hit is None:
        return None
    j, old, new = hit
    return line[:j] + new + line[j + len(old):]


def op_relational(line: str, go: bool) -> str | None:
    return swap_at(line, first_token(line, {" == ": " != ", " != ": " == ", " <= ": " > ",
                                            " >= ": " < ", " < ": " >= ", " > ": " <= "}))


def op_logical(line: str, go: bool) -> str | None:
    tokens = {" && ": " || ", " || ": " && "} if go else {" and ": " or ", " or ": " and "}
    return swap_at(line, first_token(line, tokens))


def op_boolean(line: str, go: bool) -> str | None:
    a, b = ("true", "false") if go else ("True", "False")
    for m in re.finditer(rf"\b({a}|{b})\b", line):
        if not in_string(line, m.start()):
            new = b if m.group(1) == a else a
            return line[:m.start()] + new + line[m.end():]
    return None


def op_negate(line: str, go: bool) -> str | None:
    body = line.strip()
    lead = line[: len(line) - len(line.lstrip())]
    if go:
        if body.startswith("if ") and body.endswith(" {") and ";" not in body:
            return f"{lead}if !({body[3:-2]}) {{"
        return None
    for kw in ("if ", "elif "):
        if body.startswith(kw) and body.endswith(":"):
            return f"{lead}{kw}not ({body[len(kw):-1]}):"
    return None


def op_return(line: str, go: bool) -> str | None:
    body = line.strip()
    if go or not body.startswith("return ") or body == "return None":
        return None
    return line[: len(line) - len(line.lstrip())] + "return None"


def op_integer(line: str, go: bool) -> str | None:
    if any(q in line for q in "\"'`"):
        return None
    m = INT_RE.search(line)
    if not m:
        return None
    return line[:m.start()] + str(int(m.group(1)) + 1) + line[m.end():]


OPERATORS = [("relational", op_relational), ("logical", op_logical), ("boolean", op_boolean),
             ("negate", op_negate), ("return", op_return), ("integer", op_integer)]


def candidates(patch_text: str) -> list[Mutant]:
    lines = patch_text.splitlines(keepends=True)
    out = []
    for idx, path, content in added_lines(lines):
        if not eligible_file(path):
            continue
        body = content.strip()
        if not body or body.startswith(SKIP_PREFIX):
            continue
        go = path.endswith(".go")
        for name, fn in OPERATORS:
            new = fn(content, go)
            if new is not None and new != content:
                out.append(Mutant(idx, path, name, content, new))
    return out


def select(cands: list[Mutant], k: int = K) -> list[Mutant]:
    """All when at most k; else evenly spaced indices, round half up. No randomness."""
    n = len(cands)
    if n <= k:
        return list(cands)
    picks = sorted({int(i * (n - 1) / (k - 1) + 0.5) for i in range(k)})
    return [cands[i] for i in picks]


def render(patch_text: str, m: Mutant) -> str:
    lines = patch_text.splitlines(keepends=True)
    raw = lines[m.index]
    ending = raw[len(raw.rstrip("\r\n")):]
    lines[m.index] = "+" + m.after + ending
    return "".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    text = Path(argv[1]).read_text(errors="surrogateescape")
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    cands = candidates(text)
    chosen = select(cands)
    rows = [f"#candidates\t{len(cands)}"]
    for n, m in enumerate(chosen, 1):
        mid = f"m{n:02d}"
        (out / f"{mid}.patch").write_text(render(text, m), errors="surrogateescape")
        rows.append("\t".join([mid, m.file, m.op, m.before.strip(), m.after.strip()]))
    (out / "mutants.tsv").write_text("\n".join(rows) + "\n", errors="surrogateescape")
    print(f"{len(cands)} candidates, {len(chosen)} mutants")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Planted breaks: a check counts only after it has been seen failing (pending director sign-off).

`factory profile prove` runs each test command on the untouched scratch worktree, then on small
reversible mutations of the code the tests should cover, one at a time, each undone before the
next. A test command is seen failing when, on a mutant, the tests ran and failed (H41's kill).
A build or collection error, exit 126 or 127, zero tests and a timeout are invalid, never kills;
so is an import crash at collection (a conftest that fails to import, a circular import) and,
for pytest, any exit but 1.
On a red base (pytest, go) a kill needs a failing test the untouched run did not have.

A lint command, or a test command given `--break PATCH`, is proven on that patch instead: the
kernel applies it with `git apply`, runs the command and reverses it. Mutants cannot make a
lint rule fire, so a lint command with no break is never seen failing.

The mutator is H41's (relational, logical, boolean, negated condition, Python return, integer),
on executable lines of non-test source files in the runner's language: never inside a string,
docstring, comment or `if TYPE_CHECKING:` block, and never in config, example, docs or benchmark
files (H45 found every surviving JS mutant in such files). Files that a test file is named
after come first; candidates are taken one per file in turn, at most K, and the first kill stops.
"""

from __future__ import annotations

import io
import re
import subprocess
import tokenize
from pathlib import Path

from factory_cli import fair_base, failing_units
from factory_cli.verify_shell import clip, run_shell

K = 6
LANGS = {
    "pytest": (".py",), "unittest": (".py",), "go": (".go",), "cargo": (".rs",),
    **{name: (".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx") for name in ("jest", "vitest", "mocha", "node-test", "npm-script")},
}
_SKIP_PARTS = {"testdata", "fixtures", "vendor", "node_modules", "dist", "build", ".factory",
               "examples", "example", "docs", "doc", "benchmarks", "benchmark", "bench"}
# Config and tooling files: a dotfile (.prettierrc.js), *.config.js, karma.conf.js, *rc.js and the
# build or docs scripts a test suite does not run.
_CONFIG_NAME = re.compile(r"\A(?:\..*|.*\.(?:config|conf)\.[cm]?[jt]s|.*rc\.[cm]?js|setup\.py|noxfile\.py|"
                          r"fabfile\.py|conf\.py|manage\.py|build\.rs|[Gg]runtfile\.js|[Gg]ulpfile\.js)\Z")
_TYPE_CHECKING = re.compile(r"(\s*)(?:el)?if\s+(?:typing\.|t\.)?TYPE_CHECKING\s*:")
_FSTRING = (getattr(tokenize, "FSTRING_START", None), getattr(tokenize, "FSTRING_END", None))
_LAYOUT = {tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING}
_SKIP_LINE = re.compile(r"\s*(?:#|//|/\*|\*|import |package |from \S+ import |def |class |func |fn |use |export \{)")
_INT = re.compile(r"(?<![\w.])(\d+)(?![\w.])")
_INVALID = re.compile(r"\[build failed\]|\[setup failed\]|SyntaxError|ERROR collecting|errors? during collection|"
                      r"ImportError while importing|ImportError while loading conftest|partially initiali[sz]ed module|"
                      r"circular import|INTERNALERROR|error\[E\d+\]|could not compile", re.I)
# pytest's exit codes: 1 is "tests failed"; 2-6 are interrupted, internal, usage (a conftest that
# fails to import), no tests, too many warnings. None of those is a test failing on the mutant.
_PYTEST_FAILED = 1


def _in_string(line: str, idx: int) -> bool:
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


def _swap(line: str, tokens: dict[str, str]) -> str | None:
    best = None
    for old, new in tokens.items():
        start = 0
        while (j := line.find(old, start)) != -1:
            if not _in_string(line, j):
                if best is None or j < best[0]:
                    best = (j, old, new)
                break
            start = j + 1
    return None if best is None else line[:best[0]] + best[2] + line[best[0] + len(best[1]):]


def _relational(line: str, py: bool) -> str | None:
    tokens = {" == ": " != ", " != ": " == ", " <= ": " > ", " >= ": " < ", " < ": " >= ", " > ": " <= "}
    if not py:
        tokens = {" === ": " !== ", " !== ": " === ", **tokens}
    return _swap(line, tokens)


def _logical(line: str, py: bool) -> str | None:
    return _swap(line, {" and ": " or ", " or ": " and "} if py else {" && ": " || ", " || ": " && "})


def _boolean(line: str, py: bool) -> str | None:
    a, b = ("True", "False") if py else ("true", "false")
    for match in re.finditer(rf"\b({a}|{b})\b", line):
        if not _in_string(line, match.start()):
            return line[:match.start()] + (b if match.group(1) == a else a) + line[match.end():]
    return None


def _negate(line: str, py: bool) -> str | None:
    body, lead = line.strip(), line[: len(line) - len(line.lstrip())]
    if py:
        for word in ("if ", "elif "):
            if body.startswith(word) and body.endswith(":"):
                return f"{lead}{word}not ({body[len(word):-1]}):"
        return None
    if body.startswith("if (") and body.endswith(") {"):
        return f"{lead}if (!({body[4:-3]})) {{"
    if body.startswith("if ") and body.endswith(" {") and ";" not in body:
        return f"{lead}if !({body[3:-2]}) {{"
    return None


def _return(line: str, py: bool) -> str | None:
    body = line.strip()
    if not py or not body.startswith("return ") or body == "return None":
        return None
    return line[: len(line) - len(line.lstrip())] + "return None"


def _integer(line: str, py: bool) -> str | None:
    if any(q in line for q in "\"'`"):
        return None
    match = _INT.search(line)
    return None if match is None else line[:match.start()] + str(int(match.group(1)) + 1) + line[match.end():]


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


OPERATORS = (("relational", _relational), ("logical", _logical), ("boolean", _boolean),
             ("negate", _negate), ("return", _return), ("integer", _integer))


def mutants_of(text: str, py: bool, rust: bool = False) -> list[dict]:
    """Every (line, operator) mutant of one file's executable code, in line order.

    Strings, docstrings, comments and TYPE_CHECKING blocks are not code: their rows are skipped
    and a trailing comment is cut off before an operator runs, then put back.
    """
    lines = text.split("\n")
    layout = _python_layout(text) if py else _c_layout(text, rust)
    if layout is None:
        return []
    skip, cut = layout
    if py:
        skip = skip | _guarded(lines)
    found = []
    for number, line in enumerate(lines, 1):
        if number in skip or not line.strip() or _SKIP_LINE.match(line):
            continue
        end = cut.get(number, len(line))
        code = line[:end].rstrip()
        tail = line[len(code):]
        if not code.strip():
            continue
        for name, operator in OPERATORS:
            after = operator(code, py)
            if after is not None and after != code:
                found.append({"line": number, "operator": name, "before": line, "after": after + tail})
    return found


def _source(path: str, exts: tuple[str, ...]) -> bool:
    parts = Path(path).parts
    return (path.endswith(exts) and not fair_base.testish(path) and not _SKIP_PARTS & set(parts[:-1])
            and not _CONFIG_NAME.match(parts[-1]))


def _stem(name: str) -> str:
    name = Path(name).name
    for pattern in (r"\Atest_(.+)\.\w+\Z", r"\A(.+)_test\.\w+\Z", r"\A(.+)\.(?:test|spec)\.\w+\Z"):
        match = re.match(pattern, name)
        if match:
            return match.group(1)
    return ""


def plan(tree: Path, files: list[str], runner: str, k: int = K) -> list[dict]:
    """At most k mutants: files a test is named after first, then one mutant per file in turn."""
    exts = LANGS.get(runner)
    if not exts:
        return []
    named = {_stem(path) for path in files if fair_base.testish(path)} - {""}
    sources = sorted((p for p in files if _source(p, exts)), key=lambda p: (Path(p).stem not in named, p))
    queues = []
    for path in sources:
        try:
            text = (tree / path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found = mutants_of(text, path.endswith(".py"), path.endswith(".rs"))
        if found:
            queues.append([{**m, "file": path} for m in found])
    picked: list[dict] = []
    while queues and len(picked) < k:
        for queue in list(queues):
            if len(picked) == k:
                break
            picked.append(queue.pop(0))
            if not queue:
                queues.remove(queue)
    return picked


def _failing(runner: str, output: str) -> set[str] | None:
    kind = "pytest" if runner == "pytest" else "go" if runner == "go" else None
    units = failing_units.failing(kind, output) if kind else None
    return set(units) if units is not None else None


def kill(runner: str, untouched: dict, broken: dict, counted: int | None) -> str:
    """killed, survived or invalid: the H41 classes for one broken run against the untouched one."""
    code = broken.get("code")
    output = broken.get("output", "") or ""
    if broken.get("result") == "error" or code in (126, 127) or counted == 0 or _INVALID.search(output):
        return "invalid"
    if code == 0:
        return "survived"
    if runner == "pytest" and code != _PYTEST_FAILED:
        return "invalid"
    if untouched.get("code") == 0:
        return "killed"
    before = _failing(runner, untouched.get("output", "") or "")
    after = _failing(runner, output)
    return "killed" if before is not None and after is not None and after - before else "survived"


def _apply(tree: Path, patch: str, reverse: bool = False) -> str | None:
    args = ["git", "-C", str(tree), "apply", "--whitespace=nowarn", *(["-R"] if reverse else []), "-"]
    proc = subprocess.run(args, input=patch, capture_output=True, text=True, check=False)
    return None if proc.returncode == 0 else (proc.stderr or proc.stdout).strip() or "git apply failed"


def run_patch(tree: Path, patch: str, command: str, timeout: int, env: dict[str, str]) -> dict:
    """Run command with patch applied, then reverse it; an apply failure is an error result."""
    problem = _apply(tree, patch)
    if problem:
        return {"result": "error", "code": None, "detail": f"break patch does not apply: {problem}"}
    try:
        return run_shell(command, tree, timeout, env)
    finally:
        _apply(tree, patch, reverse=True)


def _run_mutant(tree: Path, mutant: dict, command: str, timeout: int, env: dict[str, str]) -> dict:
    path = tree / mutant["file"]
    original = path.read_bytes()
    lines = original.decode("utf-8").split("\n")
    lines[mutant["line"] - 1] = mutant["after"]
    path.write_bytes("\n".join(lines).encode("utf-8"))
    try:
        return run_shell(command, tree, timeout, env)
    finally:
        path.write_bytes(original)


def unproven(recipe: dict | None, commands: list[str]) -> list[str]:
    """The commands the recipe never saw failing on a planted break (all of them without a recipe)."""
    seen = {c.get("command") for c in ((recipe or {}).get("commands") or [])
            if isinstance(c.get("break"), dict) and c["break"].get("seen_failing")}
    return [command for command in commands if command not in seen]


def seen_failing(tree: Path, files: list[str], kind: str, runner: str, command: str, untouched: dict,
                 timeout: int, env: dict[str, str], counter, patch: str | None = None) -> dict:
    """The break record for one command: {seen_failing, how, tried, killed_by?, note}."""
    if patch is not None:
        outcome = run_patch(tree, patch, command, timeout, env)
        verdict = kill(runner, untouched, outcome, counter(outcome))
        return {"seen_failing": verdict == "killed", "how": "break patch", "tried": 1, "result": verdict,
                "detail": clip(outcome.get("detail", ""))}
    if kind != "test":
        return {"seen_failing": False, "how": "none", "tried": 0, "result": "not run",
                "detail": "a lint command is proven only on a break patch (--break)"}
    tried = 0
    for mutant in plan(tree, files, runner):
        tried += 1
        outcome = _run_mutant(tree, mutant, command, timeout, env)
        if kill(runner, untouched, outcome, counter(outcome)) == "killed":
            where = f"{mutant['file']}:{mutant['line']} {mutant['operator']}"
            return {"seen_failing": True, "how": "mutant", "tried": tried, "result": "killed", "killed_by": where,
                    "detail": clip(outcome.get("detail", ""))}
    note = "no mutant could be made" if tried == 0 else f"no kill in {tried} mutants"
    return {"seen_failing": False, "how": "mutant", "tried": tried, "result": "survived", "detail": note}

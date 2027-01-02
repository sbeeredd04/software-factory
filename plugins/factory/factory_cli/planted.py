"""Planted breaks: whether each check was seen failing, an advisory signal (pending director sign-off).

The result is recorded in the recipe and shown by verify, but it never refuses a verdict, land
or seal: on 118 natural model patches it caught nothing the revert check missed (H45n).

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

import contextlib
import os
import re
import subprocess
from collections.abc import Callable
from pathlib import Path

from factory_cli import code_rows, fair_base, failing_units
from factory_cli.common import from_project
from factory_cli.verify_shell import clip, run_shell

K = 6
LANGS = {
    "pytest": (".py",), "unittest": (".py",), "go": (".go",), "cargo": (".rs",),
    **{name: (".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx") for name in ("jest", "vitest", "mocha", "node-test", "npm-script")},
}
_SKIP_PARTS = {"testdata", "fixtures", "vendor", "node_modules", "dist", "build", ".factory",
               "examples", "example", "docs", "doc", "benchmarks", "benchmark", "bench"}
# Config and tooling files: a dotfile (.prettierrc.js), *.config.js, karma.conf.js and the build
# scripts a test suite does not run.
_CONFIG_NAME = re.compile(r"\A(?:\..*|.*\.(?:config|conf)\.[cm]?[jt]s|setup\.py|noxfile\.py|"
                          r"fabfile\.py|manage\.py|build\.rs|[Gg]runtfile\.js|[Gg]ulpfile\.js)\Z")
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


OPERATORS = (("relational", _relational), ("logical", _logical), ("boolean", _boolean),
             ("negate", _negate), ("return", _return), ("integer", _integer))


def mutants_of(text: str, py: bool, rust: bool = False) -> list[dict]:
    """Every (line, operator) mutant of one file's executable code, in line order.

    Strings, docstrings, comments and TYPE_CHECKING blocks are not code: their rows are skipped
    and a trailing comment is cut off before an operator runs, then put back.
    """
    lines = text.split("\n")
    layout = code_rows.layout(text, py, rust)
    if layout is None:
        return []
    skip, cut = layout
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


def _source(tree: Path, path: str, exts: tuple[str, ...]) -> bool:
    parts = Path(path).parts
    return (path.endswith(exts) and not fair_base.testish(path, tree) and not _SKIP_PARTS & set(parts[:-1])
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
    named = {_stem(path) for path in files if fair_base.testish(path, tree)} - {""}
    sources = sorted((p for p in files if _source(tree, p, exts)), key=lambda p: (Path(p).stem not in named, p))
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


def _apply(tree: Path, patch: str, reverse: bool = False, *, private: bool = False) -> str | None:
    args = ["git", "-C", str(tree), "apply", "--whitespace=nowarn", *(["-R"] if reverse else []), "-"]
    # Git replaces the file. Do not expose a private checkout through the caller's default creation mode.
    mask = 0o077 if private and os.name == "posix" else -1
    proc = subprocess.run(args, input=patch, capture_output=True, text=True, check=False, umask=mask)
    return None if proc.returncode == 0 else (proc.stderr or proc.stdout).strip() or "git apply failed"


Window = Callable[[list[str]], contextlib.AbstractContextManager]


def no_window(_paths: list[str]) -> contextlib.AbstractContextManager:
    return contextlib.nullcontext()


def _note(journal: tuple[Path, dict] | None, source: Path, path: str, planted: bytes) -> None:
    """Tell the journal what is planted at path: after a kill it is taken out again, and not kept as newer work."""
    if journal is not None:
        fair_base.note(journal[0], path, planted, access=source.lstat().st_mode)


def _touched(tree: Path, patch: str) -> list[str] | str:
    """The files a patch writes (both sides of a rename), named from the project, or why git cannot apply it there: git passes
    over what a patch names outside the folder it runs in, and says nothing."""
    # Git may list only the destination of a rename. Read the reverse inventory too, without writing it.
    fields = []
    directions = ([], ["-R"]) if "\nrename " in patch else ([],)
    for flags in directions:
        args = ["git", "-C", str(tree), "apply", "--numstat", "-z", *flags, "-"]
        proc = subprocess.run(args, input=patch.encode("utf-8"), capture_output=True, check=False)
        if proc.returncode != 0:
            return (proc.stderr or proc.stdout).decode("utf-8", "replace").strip() or "git apply failed"
        fields.extend(proc.stdout.decode("utf-8", "surrogateescape").removesuffix("\0").split("\0"))
    paths, index = [], 0
    while index < len(fields) and fields[index]:
        head = fields[index].split("\t", 2)
        if len(head) >= 3 and head[2]:
            paths.append(head[2])
            index += 1
        else:  # a rename: the numstat record is followed by the old and new paths
            paths += fields[index + 1:index + 3]
            index += 3
    names = sorted(set(from_project(tree, paths)))
    if any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
        return "it names a path outside the project"
    return names or (
        "it names no file of the project; make it with git diff, which names files from the top of the repository")


def run_patch(tree: Path, patch: str, command: str, timeout: int, env: dict[str, str],
              window: Window = no_window) -> dict:
    """Run with the patch applied. A checkout has a journal to restore it. Only scratch needs a reverse patch."""
    touched = _touched(tree, patch)
    if isinstance(touched, str):
        return {"result": "error", "code": None, "detail": f"break patch does not apply: {touched}"}
    with window(touched) as journal:
        problem = _apply(tree, patch, private=journal is not None)
        if problem:
            return {"result": "error", "code": None, "detail": f"break patch does not apply: {problem}"}
        if journal is not None:
            fair_base.note_applied(journal[0], tree, touched)
        try:
            return run_shell(command, tree, timeout, env)
        finally:
            if journal is None:
                _apply(tree, patch, reverse=True)


def _run_mutant(tree: Path, mutant: dict, command: str, timeout: int, env: dict[str, str],
                window: Window = no_window) -> dict:
    path = tree / mutant["file"]
    with window([mutant["file"]]) as journal:
        original = path.read_bytes()
        lines = original.decode("utf-8").split("\n")
        lines[mutant["line"] - 1] = mutant["after"]
        broken = "\n".join(lines).encode("utf-8")
        _note(journal, path, mutant["file"], broken)
        path.write_bytes(broken)
        try:
            return run_shell(command, tree, timeout, env)
        finally:
            if journal is None:
                path.write_bytes(original)


def valid_check(row: object) -> bool:
    """A saved command is evidence only for the same role and command text."""
    return isinstance(row, dict) and row.get("kind") in ("test", "lint") and isinstance(row.get("command"), str)


def unproven(recipe: dict | None, checks: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Preserve check order and role when comparing against past detections."""
    rows = (recipe or {}).get("commands")
    seen = {(c["kind"], c["command"]) for c in (rows if isinstance(rows, list) else [])
            if valid_check(c) and isinstance(c.get("break"), dict) and c["break"].get("seen_failing") is True}
    return [check for check in checks if check not in seen]


def seen_failing(tree: Path, files: list[str], kind: str, runner: str, command: str, untouched: dict,
                 timeout: int, env: dict[str, str], counter, patch: str | None = None,
                 window: Window = no_window) -> dict:
    """The break record for one command: {seen_failing, how, tried, killed_by?, note}.

    window(paths) wraps each write to the tree: in the project's checkout, a fair_base journal.
    """
    if patch is not None:
        outcome = run_patch(tree, patch, command, timeout, env, window)
        verdict = kill(runner, untouched, outcome, counter(outcome))
        return {"seen_failing": verdict == "killed", "how": "break patch", "tried": 1, "result": verdict,
                "detail": clip(outcome.get("detail", ""))}
    if kind != "test":
        return {"seen_failing": False, "how": "none", "tried": 0, "result": "not run",
                "detail": "a lint command is proven only on a break patch (--break)"}
    tried = 0
    for mutant in plan(tree, files, runner):
        tried += 1
        outcome = _run_mutant(tree, mutant, command, timeout, env, window)
        if kill(runner, untouched, outcome, counter(outcome)) == "killed":
            where = f"{mutant['file']}:{mutant['line']} {mutant['operator']}"
            return {"seen_failing": True, "how": "mutant", "tried": tried, "result": "killed", "killed_by": where,
                    "detail": clip(outcome.get("detail", ""))}
    note = "no mutant could be made" if tried == 0 else f"no kill in {tried} mutants"
    return {"seen_failing": False, "how": "mutant", "tried": tried, "result": "survived", "detail": note}

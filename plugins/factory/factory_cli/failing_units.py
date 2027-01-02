"""The tests a failing run names, and which of them the base run does not explain.

A configured test that fails on the change runs once, whole, on a clean checkout of base_sha. When
that run is red too, the two outputs are compared one failing test at a time. Two runners are
read: pytest (the short test summary, checked against the counts in its last line) and `go test`
in package list mode (`--- FAIL: TestX` inside a failing package, or a package whose build
failed). Any other runner, or output these readers cannot place, gives None, and the caller keeps
the whole-command comparison.

A unit is a pytest node id (or a test file that failed to collect), a Go `package::TestName`, a
bare Go package whose build failed, or `package::` for a Go package that failed without naming a
test (its binary exited early). A unit that fails on the change is a regression only on
positive evidence, and its file must be part of the change's tree. "passes on the base" needs the
base run to name that very unit as passed: the base side runs base_command, which puts the runner's
own flag on its command line so pytest lists each pass (`PASSED <id>`, as many as its tally counts)
and go test prints `--- PASS: TestX`. On the command line the flag reaches that runner only, never
a process its tests start, and never replaces the user's go env settings. A unit the base skipped,
deselected, xfailed or never reached is not a pass there. "builds on the base" needs a base package
that ran to its end. A package that names no failing test passed on the base only when its base run
ended `ok`, listed passes and nothing skipped or failed, and every test it started (`=== RUN`)
printed its own result line. "is not on
the base" reads the base tree: the file, or the test's declaration, is missing. Nothing read here
reaches a shell.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from factory_cli import shell

PASSES, ABSENT, BUILDS = "passes", "absent", "builds"
PHRASES = {
    PASSES: "passes on the base, fails on the change",
    ABSENT: "fails on the change and is not on the base",
    BUILDS: "builds on the base, fails to build on the change",
}

_SHELL = re.compile(r"[;&|<>`$()\n]")
_PY_HEADER = re.compile(r"^=+ short test summary info =+$")
_PY_LINE = re.compile(r"^(FAILED|ERROR) (\S.*)$")
_PY_PASSED = re.compile(r"^PASSED (\S.*)$")
_PY_TALLY = re.compile(r"^=*\s*(\d+ [a-z].*?) in \d+(?:\.\d+)?s\b")
_PY_STOP = re.compile(r"^!{3,} ")
_GO_TEST = re.compile(r"^--- (PASS|FAIL|SKIP): (\S+)")
_GO_RUN = re.compile(r"^=== RUN\s+([^/\s]+)\s*$")
_GO_END = re.compile(r"^(ok  |FAIL|\?   )\t(\S+)(.*)$")
_GO_STOP = re.compile(r"^(?:panic: |fatal error: )")
_GO_SUMMARY = re.compile(r"^(?:PASS|FAIL)$")
_GO_COVERAGE = re.compile(r"^coverage: ")
_GO_MODULE = re.compile(r"^module\s+(\S+)", re.MULTILINE)
_GO_RANK = {"PASS": 0, "SKIP": 1, "FAIL": 2}
# Put on the base run's command line just after the runner: `go test`, or the last token named
# pytest or py.test. A command that cannot be placed runs as configured, and its base output then
# names no pass: nothing is blamed as passing there.
_PASS_FLAGS = {"pytest": "-rfEp", "go": "-v"}
_RUNNER_AT = {
    "pytest": re.compile(r"(?:^|\s)(?:\S*/)?(?:pytest|py\.test)(?=\s|$)"),
    "go": re.compile(r"^\s*go\s+test(?=\s|$)"),
}


@dataclass(frozen=True)
class Trees:
    """The base checkout, the change's working tree, and the change's files (none git-ignored)."""

    base: Path
    change: Path
    files: frozenset[str]


def direct_words(command: str) -> list[str]:
    """Split a single literal command, leaving compound or malformed commands opaque."""
    if _SHELL.search(command):
        return []
    try:
        return shlex.split(command)
    except ValueError:
        return []


def runner(command: str) -> str | None:
    """`pytest` or `go` when the command runs one of them directly, else None."""
    return runner_argv(words) if (words := direct_words(command)) else None


def runner_argv(tokens: list[str]) -> str | None:
    """Identify the runner of one parsed command. Only runner() determines whether it can be rewritten."""
    if tokens[:2] == ["go", "test"]:
        return "go"
    # A script can take "pytest" as data. Adding runner flags to that script can
    # make the working base fail and hide a regression on the change.
    words = shell.command_words(tokens)
    if shell.command_name(words) in ("uv", "poetry", "pipenv") and words[1:2] == ["run"]:
        words = words[2:]
        while words:
            if words[0] == "--with":
                words = words[2:]
            elif words[0] in ("--frozen", "--locked", "--no-sync", "--offline", "--") or words[0].startswith("--with="):
                words = words[1:]
            else:
                break
    name = shell.command_name(words)
    if name in ("pytest", "py.test"):
        return "pytest"
    if re.fullmatch(r"python[0-9.]*", name):
        args = iter(words[1:])
        for arg in args:
            if arg == "-m":
                return "pytest" if next(args, None) == "pytest" else None
            if arg in ("-W", "-X", "--check-hash-based-pycs"):
                next(args, None)
            elif not re.fullmatch(r"-[bBdEiIOPqRsSuvx]+|-[WX].+", arg):
                break
    return None


def base_command(kind: str, command: str) -> str:
    """The base run's command: the runner's flag that lists each passing test, right after the runner."""
    found = list(_RUNNER_AT[kind].finditer(command))
    if not found:
        return command
    at = found[-1].end()
    return f"{command[:at]} {_PASS_FLAGS[kind]}{command[at:]}"


def failing(kind: str, output: str) -> list[str] | None:
    """The units a failing run names, in order; None when the output cannot be placed."""
    if kind == "pytest":
        read = _py_read(output)
        units = read[0] if read else None
    else:
        units = _go_failing(output)
    return units or None


def unexplained(kind: str, command: str, units: list[str], base_output: str, trees: Trees) -> dict[str, list[str]] | None:
    """The failing units the base run does not explain, by reason; None when there are none."""
    if kind == "pytest":
        found = _py_unexplained(units, base_output, trees)
    else:
        found = _go_unexplained(units, base_output, trees)
    return found or None


def _py_nodeid(rest: str) -> str:
    return rest.split(" - ", 1)[0].strip()


def _py_read(output: str) -> tuple[list[str], bool, frozenset[str] | None] | None:
    """The summary's failing units, whether the run stopped early, and its passes; None when unreadable.

    The passes are None when the summary does not list as many as the tally counts.
    """
    lines = output.splitlines()
    starts = [index for index, line in enumerate(lines) if _PY_HEADER.match(line)]
    if len(starts) != 1:
        return None  # no summary, or a second header printed by a test: the summary is not certain
    words: list[str] = []
    units: list[str] = []
    passed: list[str] = []
    tally = None
    for line in lines[starts[0] + 1:]:
        match = _PY_LINE.match(line)
        if match:
            words.append(match.group(1))
            node = _py_nodeid(match.group(2))
            if node not in units:
                units.append(node)
        elif _PY_PASSED.match(line):
            passed.append(line[len("PASSED "):].strip())
        elif _PY_TALLY.match(line):
            tally = line
    if tally is None:
        return None
    if words.count("FAILED") != _count(tally, r"failed") or words.count("ERROR") != _count(tally, r"errors?"):
        return None  # the summary does not list every failure: -r narrowed it, or the lines are not pytest's
    stopped = any(_PY_STOP.match(line) for line in lines)
    return units, stopped, frozenset(passed) if len(passed) == _count(tally, r"passed") else None


def _count(tally: str, word: str) -> int:
    match = re.search(rf"\b(\d+) {word}\b", tally)
    return int(match.group(1)) if match else 0


def _py_stem(unit: str) -> str:
    """A node id without its parametrisation: one test, whatever its cases are called."""
    head, sep, last = unit.rpartition("::")
    return f"{head}{sep}{last.split('[', 1)[0]}" if sep else unit


def _py_unexplained(units: list[str], base_output: str, trees: Trees) -> dict[str, list[str]]:
    base = _py_read(base_output)
    if base is None:
        return {}
    base_units, stopped, passed = base
    explained = {_py_stem(unit) for unit in base_units}
    found: dict[str, list[str]] = {}
    for unit in units:
        path = unit.split("::", 1)[0]
        if path not in trees.files:
            continue  # outside the change's tree, or git-ignored: never blamed on the change
        if _py_stem(unit) in explained or path in explained or stopped:
            continue
        reason = _py_reason(unit, path, trees.base, passed)
        if reason:
            found.setdefault(reason, []).append(unit)
    return found


def _py_reason(unit: str, path: str, base: Path, passed: frozenset[str] | None) -> str | None:
    if not (base / path).is_file():
        return ABSENT
    if "::" not in unit:  # a file that fails to collect on the change: did any of its tests pass?
        return PASSES if passed and any(node.split("::", 1)[0] == path for node in passed) else None
    if passed and unit in passed:
        return PASSES
    name = _py_stem(unit).rpartition("::")[2]
    if _declares(base / path, rf"^\s*(?:async\s+)?def\s+{re.escape(name)}\s*\("):
        return None  # on the base, but not recorded as passing there: skipped, deselected, xfailed
    return ABSENT


def _declares(path: Path, pattern: str) -> bool:
    try:
        return re.search(pattern, path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE) is not None
    except OSError:
        return False


def _go_blocks(output: str) -> dict[str, dict]:
    """Per package: its end word, whether it failed to build or stopped, its top-level tests and
    the top-level tests -v saw start.

    A test binary that runs to its end prints a bare PASS or FAIL (then any coverage line) just
    before the go command's FAIL line; one that exits early (os.Exit, log.Fatal, a panic) does not.
    A test that printed without a newline glues its result line to that output, so it started but
    shows no result.
    """
    blocks: dict[str, dict] = {}
    tests: dict[str, str] = {}
    ran: set[str] = set()
    stopped, last = False, ""
    for line in output.splitlines():
        test = _GO_TEST.match(line)
        end = None if test else _GO_END.match(line)
        started = None if test or end else _GO_RUN.match(line)
        if test:  # a test run more than once (-count) keeps its worst result
            name, result = test.group(2), test.group(1)
            tests[name] = max(result, tests.get(name, result), key=_GO_RANK.__getitem__)
        elif started:
            ran.add(started.group(1))
        elif _GO_STOP.match(line):
            stopped = True
        elif end:
            word, package, rest = end.groups()
            word = word.strip()
            broken = "[build failed]" in rest or "[setup failed]" in rest
            finished = word != "FAIL" or broken or bool(_GO_SUMMARY.match(last))
            blocks[package] = {"word": word, "broken": broken, "tests": tests, "ran": ran,
                               "stopped": stopped or not finished}
            tests, ran, stopped, last = {}, set(), False, ""
            continue
        if not _GO_COVERAGE.match(line):
            last = line
    return blocks


def _go_failing(output: str) -> list[str]:
    units: list[str] = []
    for package, block in _go_blocks(output).items():
        if block["word"] != "FAIL":
            continue
        if block["broken"]:
            units.append(package)
            continue
        names = [name for name, result in block["tests"].items() if result == "FAIL"]
        if not names:  # the binary exited early: log.Fatal, os.Exit, TestMain, a panic outside a test
            units.append(f"{package}::")
            continue
        units.extend(f"{package}::{name}" for name in names)
    return units


def _go_module(root: Path) -> str | None:
    try:
        module = _GO_MODULE.search((root / "go.mod").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return module.group(1) if module else None


def _go_rel(package: str, module: str) -> str | None:
    if package == module:
        return "."
    if package.startswith(module + "/") and ".." not in package.split("/"):
        return package[len(module) + 1:]
    return None


def _go_unexplained(units: list[str], base_output: str, trees: Trees) -> dict[str, list[str]]:
    blocks = _go_blocks(base_output)
    module = _go_module(trees.change)
    if not blocks or module is None:
        return {}
    found: dict[str, list[str]] = {}
    for unit in units:
        package, sep, name = unit.partition("::")
        rel = _go_rel(package, module)
        if rel is None:
            continue
        if sep and not name:  # failed on the change without naming a test
            if _go_clean_pass(rel, blocks.get(package), trees):
                found.setdefault(PASSES, []).append(package)
            continue
        reason = _go_reason(name, rel, blocks.get(package), trees)
        if reason:
            found.setdefault(reason, []).append(unit)
    return found


def _go_clean_pass(rel: str, block: dict | None, trees: Trees) -> bool:
    """The base ran the package to `ok`, listing passes and nothing skipped or failed.

    Every test that started must show its own result: one glued to its output may have failed or
    skipped unseen.
    """
    mine = any(path.endswith(".go") and PurePosixPath(path).parent.as_posix() == rel for path in trees.files)
    if not mine or block is None or block["broken"] or block["stopped"] or block["word"] != "ok":
        return False
    return set(block["tests"].values()) == {"PASS"} and block["ran"] <= set(block["tests"])


def _go_reason(name: str, rel: str, block: dict | None, trees: Trees) -> str | None:
    pattern = rf"^func\s+{re.escape(name)}\s*\(" if name else None
    mine = [path for path in trees.files if path.endswith(".go") and PurePosixPath(path).parent.as_posix() == rel]
    if pattern is None and not mine:
        return None
    if pattern is not None and not any(_declares(trees.change / path, pattern) for path in mine if path.endswith("_test.go")):
        return None  # the test is not declared in a file of the change: git-ignored, or generated
    on_base = sorted((trees.base / rel).glob("*.go")) if (trees.base / rel).is_dir() else []
    if block is None:
        return ABSENT if not on_base else None
    if block["broken"]:
        return None
    results = block["tests"].values()
    if pattern is None:  # built on the base only if its test binary ran: to its end, or to a pass
        ran = block["word"] == "ok" or "PASS" in results or (block["word"] == "FAIL" and not block["stopped"])
        return BUILDS if ran else None
    if block["tests"].get(name) == "PASS":
        return PASSES
    if block["stopped"]:
        return None
    tests = [path for path in on_base if path.name.endswith("_test.go")]
    return None if any(_declares(path, pattern) for path in tests) else ABSENT

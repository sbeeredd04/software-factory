"""The tests a failing run names, and which of them the base run does not explain.

A configured test that fails on the change runs once, whole, on a clean checkout of base_sha. When
that run is red too, the two outputs are compared one failing test at a time. Two runners are
read: pytest (the short test summary, checked against the counts in its last line) and `go test`
in package list mode (`--- FAIL: TestX` inside a failing package, or a package whose build
failed). Any other runner, or output these readers cannot place, gives None, and the caller keeps
the whole-command comparison.

A unit is a pytest node id (or a test file that failed to collect), a Go `package::TestName`, or
a bare Go package whose build failed. A unit that fails on the change is a regression only on
positive evidence: the base run went to the end without failing it, and the unit's file is part of
the change's tree. Nothing read here reaches a shell.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

PASSES, ABSENT, BUILDS = "passes", "absent", "builds"
PHRASES = {
    PASSES: "passes on the base, fails on the change",
    ABSENT: "fails on the change and is not on the base",
    BUILDS: "builds on the base, fails to build on the change",
}

_SHELL = re.compile(r"[;&|<>`$()\n]")
_PY_HEADER = re.compile(r"^=+ short test summary info =+$")
_PY_LINE = re.compile(r"^(FAILED|ERROR) (\S.*)$")
_PY_TALLY = re.compile(r"^=*\s*(\d+ [a-z].*?) in \d+(?:\.\d+)?s\b")
_PY_STOP = re.compile(r"^!{3,} ")
_GO_TEST = re.compile(r"^--- (PASS|FAIL|SKIP): (\S+)")
_GO_END = re.compile(r"^(ok  |FAIL|\?   )\t(\S+)(.*)$")
_GO_STOP = re.compile(r"^(?:panic: |fatal error: )")
_GO_SUMMARY = re.compile(r"^(?:PASS|FAIL)$")
_GO_COVERAGE = re.compile(r"^coverage: ")
_GO_MODULE = re.compile(r"^module\s+(\S+)", re.MULTILINE)


@dataclass(frozen=True)
class Trees:
    """The base checkout, the change's working tree, and the change's files (none git-ignored)."""

    base: Path
    change: Path
    files: frozenset[str]


def runner(command: str) -> str | None:
    """`pytest` or `go` when the command runs one of them directly, else None."""
    if _SHELL.search(command):
        return None
    try:
        tokens = shlex.split(command)
    except ValueError:
        return None
    if tokens[:2] == ["go", "test"]:
        return "go"
    return "pytest" if any(Path(token).name in ("pytest", "py.test") for token in tokens) else None


def failing(kind: str, output: str) -> list[str] | None:
    """The units a failing run names, in order; None when the output does not name them all."""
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
        found = _go_unexplained(command, units, base_output, trees)
    return found or None


def _py_nodeid(rest: str) -> str:
    return rest.split(" - ", 1)[0].strip()


def _py_read(output: str) -> tuple[list[str], bool] | None:
    """The short summary's failing units and whether the run stopped early; None when unreadable."""
    lines = output.splitlines()
    starts = [index for index, line in enumerate(lines) if _PY_HEADER.match(line)]
    if not starts:
        return None
    words: list[str] = []
    units: list[str] = []
    tally = None
    for line in lines[starts[-1] + 1:]:
        match = _PY_LINE.match(line)
        if match:
            words.append(match.group(1))
            node = _py_nodeid(match.group(2))
            if node not in units:
                units.append(node)
        elif _PY_TALLY.match(line):
            tally = line
    if tally is None or any(any(ord(char) < 32 for char in unit) for unit in units):
        return None
    if words.count("FAILED") != _count(tally, r"failed") or words.count("ERROR") != _count(tally, r"errors?"):
        return None  # the summary does not list every failure: -r narrowed it, or the lines are not pytest's
    stopped = any(_PY_STOP.match(line) for line in lines)
    return units, stopped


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
    base_units, stopped = base
    explained = {_py_stem(unit) for unit in base_units}
    found: dict[str, list[str]] = {}
    for unit in units:
        path = unit.split("::", 1)[0]
        pure = PurePosixPath(path)
        if pure.is_absolute() or ".." in pure.parts or path not in trees.files:
            continue  # outside the change's tree, or git-ignored: never blamed on the change
        if _py_stem(unit) in explained or path in explained or stopped:
            continue
        found.setdefault(_py_reason(unit, path, trees.base), []).append(unit)
    return found


def _py_reason(unit: str, path: str, base: Path) -> str:
    if not (base / path).is_file():
        return ABSENT
    if "::" not in unit:
        return PASSES  # the file collects on the base
    name = _py_stem(unit).rpartition("::")[2]
    return PASSES if _declares(base / path, rf"^\s*(?:async\s+)?def\s+{re.escape(name)}\s*\(") else ABSENT


def _declares(path: Path, pattern: str) -> bool:
    try:
        return re.search(pattern, path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE) is not None
    except OSError:
        return False


def _go_blocks(output: str) -> dict[str, dict]:
    """Per package: its end word, whether it failed to build or stopped, and its top-level tests.

    A test binary that runs to its end prints a bare PASS or FAIL (then any coverage line) just
    before the go command's FAIL line; one that exits early (os.Exit, log.Fatal, a panic) does not.
    """
    blocks: dict[str, dict] = {}
    tests: dict[str, str] = {}
    stopped, last = False, ""
    for line in output.splitlines():
        test = _GO_TEST.match(line)
        end = None if test else _GO_END.match(line)
        if test:
            tests[test.group(2)] = test.group(1)
        elif _GO_STOP.match(line):
            stopped = True
        elif end:
            word, package, rest = end.groups()
            word = word.strip()
            broken = "[build failed]" in rest or "[setup failed]" in rest
            finished = word != "FAIL" or broken or bool(_GO_SUMMARY.match(last))
            blocks[package] = {"word": word, "broken": broken, "tests": tests, "stopped": stopped or not finished}
            tests, stopped, last = {}, False, ""
            continue
        if not _GO_COVERAGE.match(line):
            last = line
    return blocks


def _go_failing(output: str) -> list[str] | None:
    units: list[str] = []
    for package, block in _go_blocks(output).items():
        if block["word"] != "FAIL":
            continue
        if block["broken"]:
            units.append(package)
            continue
        names = [name for name, result in block["tests"].items() if result == "FAIL"]
        if not names:
            return None  # a package that failed without naming a test: a panic outside one, TestMain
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


def _go_unexplained(command: str, units: list[str], base_output: str, trees: Trees) -> dict[str, list[str]]:
    blocks = _go_blocks(base_output)
    module = _go_module(trees.change)
    if not blocks or module is None:
        return {}
    failfast = any(token in ("-failfast", "-failfast=true", "--failfast") for token in shlex.split(command))
    found: dict[str, list[str]] = {}
    for unit in units:
        package, _, name = unit.partition("::")
        rel = _go_rel(package, module)
        if rel is None:
            continue
        reason = _go_reason(name, rel, blocks.get(package), failfast, trees)
        if reason:
            found.setdefault(reason, []).append(unit)
    return found


def _go_reason(name: str, rel: str, block: dict | None, failfast: bool, trees: Trees) -> str | None:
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
    if pattern is None:
        return BUILDS
    seen = block["tests"].get(name)
    if seen == "FAIL" or (seen is None and block["word"] == "FAIL" and (block["stopped"] or failfast)):
        return None
    tests = [path for path in on_base if path.name.endswith("_test.go")]
    return PASSES if any(_declares(path, pattern) for path in tests) else ABSENT

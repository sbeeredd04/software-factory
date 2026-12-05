"""The tests a failing run names, and a narrow command that runs only those tests again.

The configured test check reads which units fail on the change, runs only those on the base and
judges each unit. Two runners are read: pytest (`FAILED` and `ERROR` summary lines) and `go test`
in package list mode (`--- FAIL: TestX` inside a failing package, or a package whose build
failed). Any other runner, or output these readers cannot place, gives None, and the caller keeps
the whole-command comparison.

A unit is a pytest node id (or a test file that failed to collect), a Go `package::TestName`, or
a bare Go package whose build failed. Each unit's state after a narrow run is one of:

- red: it fails there;
- clear: it ran and passed there (a bare package: it builds);
- absent: it does not exist there;
- unknown: the output does not say.

Unit names come from the project's own test output. They are quoted before they reach a shell.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path

MAX_UNITS = 50
RED, CLEAR, ABSENT, UNKNOWN = "red", "clear", "absent", "unknown"

_SHELL = re.compile(r"[;&|<>`$()\n]")
_PY_LINE = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS) (\S.*)$")
_PY_MISSING = re.compile(r"^ERROR: (?:not found|file or directory not found): (\S.*)$")
_GO_TEST = re.compile(r"^--- (PASS|FAIL|SKIP): (\S+)")
_GO_END = re.compile(r"^(ok  |FAIL|\?   )\t(\S+)(.*)$")
_GO_MODULE = re.compile(r"^module\s+(\S+)", re.MULTILINE)


@dataclass
class Plan:
    """A narrow command for the units present in a tree; None when none are."""

    command: str | None
    units: list[str]
    absent: list[str]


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
    return "pytest" if _pytest_at(tokens) is not None else None


def failing(kind: str, output: str) -> list[str] | None:
    """The units a failing run names, in order; None when the output does not name them all."""
    units = _py_failing(output) if kind == "pytest" else _go_failing(output)
    return units or None


def targeted(kind: str, command: str, units: list[str], tree: Path) -> Plan | None:
    """A command that runs only these units in tree; None when the command cannot be narrowed."""
    tokens = shlex.split(command)
    if kind == "pytest":
        return _py_plan(command, tokens, units, tree)
    return _go_plan(tokens, units, tree)


def states(kind: str, output: str, units: list[str]) -> dict[str, str]:
    """Each unit's state, read from the output of a targeted command."""
    reader = _py_states if kind == "pytest" else _go_states
    return reader(output, units)


def _pytest_at(tokens: list[str]) -> int | None:
    for index, token in enumerate(tokens):
        if Path(token).name in ("pytest", "py.test"):
            return index
    return None


def _py_nodeid(rest: str) -> str:
    return rest.split(" - ", 1)[0].strip()


def _py_failing(output: str) -> list[str]:
    units: list[str] = []
    for line in output.splitlines():
        match = _PY_LINE.match(line)
        if match and match.group(1) in ("FAILED", "ERROR"):
            node = _py_nodeid(match.group(2))
            if node not in units:
                units.append(node)
    return units


def _py_plan(command: str, tokens: list[str], units: list[str], tree: Path) -> Plan | None:
    start = _pytest_at(tokens)
    if start is None:
        return None
    if any(not token.startswith("-") and (tree / token).exists() for token in tokens[start + 1:]):
        return None  # aimed at a path: node ids would add to it, not narrow it
    present: list[str] = []
    absent: list[str] = []
    for unit in units:
        path = Path(unit.split("::", 1)[0])
        if path.is_absolute() or ".." in path.parts:
            return None
        (present if (tree / path).exists() else absent).append(unit)
    if not present:
        return Plan(None, [], absent)
    quoted = " ".join(shlex.quote(unit) for unit in present)
    return Plan(f"{command} -rA {quoted}", present, absent)


def _py_states(output: str, units: list[str]) -> dict[str, str]:
    seen: dict[str, str] = {}
    missing: list[str] = []
    for line in output.splitlines():
        gone = _PY_MISSING.match(line)
        if gone:
            missing.append(gone.group(1).strip())
            continue
        match = _PY_LINE.match(line)
        if match:
            seen[_py_nodeid(match.group(2))] = match.group(1)
    result: dict[str, str] = {}
    for unit in units:
        word = seen.get(unit)
        if any(name == unit or name.endswith("/" + unit) for name in missing):
            result[unit] = ABSENT
        elif word in ("FAILED", "ERROR", "XFAIL") or seen.get(unit.split("::", 1)[0]) == "ERROR":
            result[unit] = RED
        elif word in ("PASSED", "XPASS"):
            result[unit] = CLEAR
        elif "::" not in unit and any(name.startswith(unit + "::") for name in seen):
            result[unit] = CLEAR  # the file collects and its tests ran
        else:
            result[unit] = UNKNOWN
    return result


def _go_blocks(output: str) -> dict[str, dict]:
    """Per package: its end word, whether it failed to build, and its top-level test results."""
    blocks: dict[str, dict] = {}
    tests: dict[str, str] = {}
    for line in output.splitlines():
        test = _GO_TEST.match(line)
        if test:
            tests[test.group(2)] = test.group(1)
            continue
        end = _GO_END.match(line)
        if end:
            word, package, rest = end.groups()
            broken = "[build failed]" in rest or "[setup failed]" in rest
            blocks[package] = {"word": word.strip(), "broken": broken, "tests": tests}
            tests = {}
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


def _go_pattern(token: str) -> bool:
    return not token.startswith("-") and (
        token == "." or token.startswith(("./", "../")) or "..." in token
    )


def _go_plan(tokens: list[str], units: list[str], tree: Path) -> Plan | None:
    try:
        module = _GO_MODULE.search((tree / "go.mod").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    if module is None:
        return None
    root = module.group(1)
    present: list[str] = []
    absent: list[str] = []
    dirs: list[str] = []
    for unit in units:
        package = unit.split("::", 1)[0]
        if package == root:
            rel = "."
        elif package.startswith(root + "/"):
            rel = "./" + package[len(root) + 1:]
        else:
            return None
        folder = tree / rel
        if ".." in Path(rel).parts or not folder.is_dir() or not any(folder.glob("*.go")):
            absent.append(unit)
            continue
        present.append(unit)
        if rel not in dirs:
            dirs.append(rel)
    if not present:
        return Plan(None, [], absent)
    names = sorted({unit.split("::", 1)[1] for unit in present if "::" in unit})
    pattern = "^(" + "|".join(re.escape(name) for name in names) + ")$" if names else "^$"
    keep = [token for token in tokens[2:] if not _go_pattern(token)]
    command = shlex.join(["go", "test", *keep, "-count=1", "-v", "-run", pattern, *dirs])
    return Plan(command, present, absent)


def _go_states(output: str, units: list[str]) -> dict[str, str]:
    blocks = _go_blocks(output)
    result: dict[str, str] = {}
    for unit in units:
        package, _, name = unit.partition("::")
        block = blocks.get(package)
        if block is None:
            result[unit] = UNKNOWN
        elif block["broken"]:
            result[unit] = RED
        elif not name:
            result[unit] = CLEAR  # the package builds
        else:
            seen = block["tests"].get(name)
            if seen == "PASS":
                result[unit] = CLEAR
            elif seen == "FAIL":
                result[unit] = RED
            elif seen is None and block["word"] == "ok":
                result[unit] = ABSENT  # the package ran and passed without it
            else:
                result[unit] = UNKNOWN  # skipped, or the package stopped before it
    return result

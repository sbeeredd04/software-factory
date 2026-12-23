"""Which tests verify runs by default: the change's own tests plus the tests related to the changed files.

pytest and go test commands run whole only when asked (`factory verify --whole-suite` or
`checks.whole_suite = true`): the whole suite took 47% of factory agent time and gave no
signal in most runs. By default those commands are aimed:

- pytest: the test files related to a changed source file, appended to the command. A test file
  is related when its name is test_<stem>.py or <stem>_test.py, or one of its import lines names
  the stem (a package's __init__.py stands for the package name).
- go test: `go test -count=1 ./<dir>` for each package that holds a changed non-test .go file.
- any other runner cannot be aimed at files: its configured command runs as before, and the
  result says the scope fell back to it.

The selection is a name and import heuristic, not a feature map. It is not yet verified as a
regression net; the feature map is the design it stands in for.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path, PurePosixPath

from factory_cli import config, facts, failing_units, fair_base
from factory_cli.common import Context, FactoryError

_IMPORT = re.compile(r"^\s*(?:from\s+\S+\s+import\s+.*|import\s+.*|from\s+\S+)$", re.MULTILINE)
_IMPORT_ELSEWHERE = re.compile(r"^\s*(?:import\s+.*|.*\bfrom\s+['\"].*|.*\brequire(?:_relative)?\b.*|use\s+.*|#\s*include\s+.*)$",
                               re.MULTILINE)  # what names another file in a language that is not Python
_MARK = re.compile(r"\Atest[_-]|[_-]?(?:unit)?(?:tests?|spec)\Z", re.IGNORECASE)  # what makes the name of a test out of a source's
_FOLDER = {"__init__", "index", "mod"}  # a file that stands for its folder
_WORD = re.compile(r"\w+")
# A pytest option that takes no next word, so that a path may follow it: letters whose last is none of -k -m -c -p -o -W -n,
# a long option with its value, and the usual long switches. Behind any other long option a path is taken for its value.
_SWITCH = re.compile(r"-[A-Za-z]*[^kmcpoWn\W]\Z|--[^=]+=|--(?:lf|ff|sw|co|pdb|verbose|quiet|exitfirst|last-failed|failed-first"
                     r"|stepwise|collect-only|strict-markers|strict-config|no-header|no-summary|disable-warnings|cache-clear)\Z")


def commands(ctx: Context, key: str) -> list[str]:
    """The configured [checks] commands under key, blanks and non-strings dropped. With no test command on record, as in a
    project that began empty, the ones its own files name: a pytest file run as a plain script tests nothing and exits 0."""
    checks = config.load(ctx).get("checks", {})
    listed = checks.get(key, []) if isinstance(checks, dict) else []
    found = [cmd for cmd in listed if isinstance(cmd, str) and cmd.strip()] if isinstance(listed, list) else []
    return found or (facts.test_commands(ctx.project) if key == "test" else [])


def whole_suite(ctx: Context, asked: bool) -> bool:
    """True when the run asked for the whole suite or checks.whole_suite is set."""
    if asked:
        return True
    checks = config.load(ctx).get("checks", {})
    value = checks.get("whole_suite", False) if isinstance(checks, dict) else False
    if not isinstance(value, bool):
        raise FactoryError("corrupt_config", "checks.whole_suite must be true or false")
    return value


def aim(command: str, files: list[str], root: Path | None = None) -> str:
    """A pytest command aimed at these test files, which stand in place of the paths it names: behind `pytest -q tests` a
    file would run with the whole folder. A command that does more than call pytest, such as `cd app && pytest`, cannot
    be aimed and comes back as it is, to run whole."""
    if not files or failing_units.runner(command) != "pytest":
        return command
    words = shlex.split(command)
    start = max(at for at, word in enumerate(words) if Path(word).name in ("pytest", "py.test")) + 1
    paths = [at for at in range(start, len(words)) if root and not words[at].startswith("-")
             and (root / words[at].split("::")[0]).exists()
             and (at == start or not words[at - 1].startswith("-") or _SWITCH.match(words[at - 1]))]
    kept = shlex.join(word for at, word in enumerate(words) if at not in paths) if paths else command
    return f"{kept} {shlex.join(files)}"


def sources(project: Path, base_sha: str) -> list[str]:
    """The change's files that are not tests, fixtures or helpers, .factory/ left out."""
    return [path for path in fair_base.changed_paths(project, base_sha) if not fair_base.testish(path, project)]


def _stems(paths: list[str]) -> set[str]:
    stems = set()
    for path in paths:
        pure = PurePosixPath(path)
        if pure.suffix != ".py":
            continue
        stem = pure.parent.name if pure.stem == "__init__" else pure.stem
        if stem:
            stems.add(stem)
    return stems


def _test_stem(name: str) -> str:
    stem = name[:-3]
    return stem[5:] if stem.startswith("test_") else stem[:-5] if stem.endswith("_test") else stem


def _imports(path: Path) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    lines = (_IMPORT if path.suffix == ".py" else _IMPORT_ELSEWHERE).findall(text)
    return {word for line in lines for word in _WORD.findall(line)}


def python_related(project: Path, files: list[str], stems: set[str], exclude: set[str]) -> list[str]:
    """Test files whose name or imports name one of the stems."""
    found = []
    for path in files:
        if path in exclude or path.startswith(".factory/") or not (path.endswith(".py") and facts.is_test(path)):
            continue
        if _test_stem(PurePosixPath(path).name) in stems or _imports(project / path) & stems:
            found.append(path)
    return found


def tied_tests(project: Path, code: list[str]) -> list[str]:
    """The test files, of any language, that a name or an import ties to these changed code files: test_price.py, price.test.js
    or PriceTest.java to price.*, a file that imports the name, and a Go test to the package it lies in."""
    named = {(PurePosixPath(path).name.split(".")[0], PurePosixPath(path).parent.name) for path in code}
    stems = {(folder if name in _FOLDER else name).lower() for name, folder in named} - {""}
    packages = {PurePosixPath(path).parent for path in code if path.endswith(".go")}
    found = []
    for path in _listed(project):
        where = PurePosixPath(path)
        if path.startswith(".factory/") or not facts.is_test(path, project):
            continue
        if (_MARK.sub("", where.name.split(".")[0]).lower() in stems or path.endswith(".go") and where.parent in packages
                or {word.lower() for word in _imports(project / path)} & stems):
            found.append(path)
    return found


def go_packages(paths: list[str]) -> list[str]:
    """./<dir> for every directory with a changed non-test .go file."""
    dirs = {PurePosixPath(path).parent.as_posix() for path in paths if path.endswith(".go") and not path.endswith("_test.go")}
    return sorted("./" if folder == "." else f"./{folder}" for folder in dirs)


def _listed(project: Path) -> list[str]:
    out = fair_base._git(project, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return sorted(path for path in str(out).split("\0") if path)


def aimed(commands: list[str], project: Path, base_sha: str, change_tests: list[str]) -> tuple[list[str], list[str]]:
    """(commands to run, configured commands that cannot be aimed). Empty commands: nothing is related."""
    changed = sources(project, base_sha)
    stems = _stems(changed)
    py_files: list[str] | None = None
    planned: list[str] = []
    unaimed: list[str] = []
    for command in commands:
        if "pytest" in command:
            if py_files is None:
                py_files = python_related(project, _listed(project), stems, set(change_tests)) if stems else []
            if py_files:
                run = aim(command, py_files, project)
                (unaimed if run == command else planned).append(run)
        elif command.startswith("go test"):
            planned.extend(
                f"go test -count=1 {package}" for package in go_packages(changed) if (project / package).is_dir()
            )
        else:
            unaimed.append(command)
    return list(dict.fromkeys(planned)), unaimed

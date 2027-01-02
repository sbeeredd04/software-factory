"""What a change overturns: earlier tests that passed before it and fail now, read by their old text.

A test the change rewrites no longer objects, and it even earns the pass: red on the base, green on the change. A deleted
one is not named anywhere. So an earlier decision could be undone and nobody was told. After a pass, verify puts every
test file back to its text from before the change, runs the ones the change edits or deletes on the changed code, and
lists the tests that passed on the base and fail now.

What a test reads is part of it: an expected file, a snapshot, test data, a helper, conftest.py, a test configuration. A
test is silenced through them as well as through its own text. So when the change edits or deletes such a file, or adds a
configuration, the earlier tests in its reach are compared in the same way. That may be every test there is, so it takes
no longer than the whole suite may (quick_suite.py); what does not end in that time is reported as not compared.

It is a list and never a gate: the ticket may ask for exactly this. The report, the pull request and `factory assumed` show
it by number, and the director strikes what was not meant (strike.py). pytest and `go test` name their tests, so a line
names them; any other runner runs whole and the line names the files whose old text fails.
"""

from __future__ import annotations

import fnmatch
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from factory_cli import facts, failing_units, fair_base, quick_suite, verify_scope
from factory_cli.verify_examples import _Base, _git
from factory_cli.verify_judge import _form, _go_change_commands, _names
from factory_cli.verify_shell import run_shell

# What configures a test runner by its name alone, wherever it lies. One that is part of a file with more in it, as the
# scripts of package.json, is not read.
_CONFIGS = (*facts.PY_CONFIGS, "jest.config.*", "vitest.config.*", "playwright.config.*", ".mocharc*", "karma.conf.*",
            "phpunit.xml*", ".rspec")


class _Unfinished(Exception):
    """A run that did not end, so nothing can be said."""


def _configures(path: str) -> bool:
    return any(fnmatch.fnmatchcase(PurePosixPath(path).name, name) for name in _CONFIGS)


def _theirs(project: Path, sha: str, changed: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Of the changed paths: (the test files of the base that the change edits or deletes, what the earlier tests read and
    the change edits, deletes or, for a configuration, adds, all that goes back to the base with them). A file that is gone
    and only sounds like a test says what it was by its old text."""
    was = set(_git(project, "diff", "--name-only", "-z", "--no-renames", "--relative", "--diff-filter=MD", sha, "--").split("\0"))
    gone = frozenset(path for path in changed if facts.sounds(path) and not (project / path).is_file())
    with fair_base.base_view(project, sha, gone) as old:
        back = [path for path in changed if fair_base.testish(path, old if path in gone else project) or _configures(path)]
        tests = {path for path in back if facts.is_test(path, old if path in gone else project)}
    read = [path for path in back if path not in tests and (path in was or _configures(path))]
    return sorted(tests & was), read, back


def _reach(project: Path, sha: str, read: list[str]) -> tuple[list[str], bool]:
    """(the earlier tests that these files can change, whether that is every earlier test). A file reaches the tests of its
    own folder and below; where that folder holds none, those of the nearest folder above that does."""
    listed = [path for path in _git(project, "ls-tree", "-r", "-z", "--name-only", sha).split("\0") if path]
    earlier = [path for path in listed if not path.startswith(".factory/") and facts.is_test(path, project)]
    found: set[str] = set()
    for path in read:
        inside = ([test for test in earlier if folder.as_posix() == "." or PurePosixPath(test).is_relative_to(folder)]
                  for folder in PurePosixPath(path).parents)
        found.update(next(filter(None, inside), []))
    return sorted(found), bool(found) and len(found) == len(earlier)


def _planned(commands: list[str], files: list[str], view: Path, project: Path | None = None) -> list[tuple[str | None, str, list[str]]]:
    """(runner, command, files) for the old text of each file; view holds that text, project the paths a command names."""
    pytest = next((command for command in commands if "pytest" in command), None)
    python = [path for path in files if pytest and path.endswith(".py")]
    golang = [path for path in files if path.endswith(".go") and any(command.startswith("go test") for command in commands)]
    rest = [path for path in files if path not in python and path not in golang]
    aimed = verify_scope.aim(pytest, python, project) if python else ""
    planned: list[tuple[str | None, str, list[str]]] = [(None if aimed == pytest else "pytest", aimed, python)] if python else []
    planned += [("go", command, golang) for command in (_go_change_commands(golang, view) if golang else [])]
    whole = {command: [path for path in rest if _form(command, path, project) == command] for command in commands}
    return planned + [(None, command, mine) for command, mine in whole.items() if mine]


def _run(base: _Base, kind: str | None, command: str, timeout: int, paths: list[str]) -> dict:
    """The command with these paths back at the base."""
    flagged = failing_units.base_command(kind, command) if kind else command
    with fair_base.reverted(base.ctx, base.ticket, base.sha, paths):
        outcome = run_shell(flagged, base.ctx.project, timeout, fair_base.base_env(base.ctx))
    if outcome["result"] == "error":
        raise _Unfinished(outcome["detail"])
    return outcome


def _blamed(base: _Base, command: str, timeout: int, files: list[str]) -> list[str]:
    """The files whose old text, each put back alone, makes a runner that names no test red: a file that only gained a test
    is not blamed for one that was deleted beside it. All of them when no single file does it."""
    alone = [path for path in files if len(files) > 1 and _run(base, None, command, timeout, [path])["code"] != 0]
    return alone or files


def _lines(units: list[str]) -> list[str]:
    """One line for each test file or package: the tests in it that no longer hold. Each line is a whole sentence, as is the
    one for a runner that names no test (found): the report numbers them among lines of other kinds."""
    found: dict[str, list[str]] = {}
    for unit in units:
        where, _, name = unit.partition("::")
        names, name = found.setdefault(where, []), name.split("[", 1)[0]
        if name and name not in names:
            names.append(name)
    return [f"the earlier test{'s' * (len(names) > 1)} {_names(names)} no longer hold{'s' * (len(names) == 1)} ({where})" if names
            else f"the earlier tests no longer load ({where})" for where, names in found.items()]


def _compared(base: _Base, planned: list[tuple[str | None, str, list[str]]], timeout: int, back: list[str], everything: list[str],
              trees: failing_units.Trees, whose: Callable[[str, list[str]], str]) -> list[str]:
    """A line for each planned run that is red with what belongs to the tests back at the base (back), and green with all
    of the change taken away. whose names the files for a runner that names no test."""
    lines: list[str] = []
    for kind, command, mine in planned:
        now = _run(base, kind, command, timeout, back)
        if now["code"] == 0:
            continue
        before = _run(base, kind, command, timeout, everything)
        if kind is None:
            if before["code"] == 0:
                lines.append(f"an earlier test no longer holds ({whose(command, mine)})")
            continue
        units = failing_units.failing(kind, now["output"]) or []
        reasons = failing_units.unexplained(kind, command, units, before["output"], trees) or {}
        lines += _lines(reasons.get(failing_units.PASSES, []) + reasons.get(failing_units.BUILDS, []))
    return lines


def _in_reach(base: _Base, commands: list[str], read: list[str], edited: list[str]) -> tuple[list[tuple[str | None, str, list[str]]], list[str]]:
    """(the runs, the tests they are about) for the earlier tests in reach of what the change edits of their reading, less
    the tests it edits themselves, which are compared already. Every test there is: the recorded commands whole."""
    project = base.ctx.project
    tests, every = _reach(project, base.sha, read) if read else ([], False)
    rest = [path for path in tests if path not in edited]
    if every and rest:
        return [(failing_units.runner(command), command, tests) for command in commands], tests
    return _planned(commands, rest, project, project), rest


def found(base: _Base, commands: list[str], timeout: int) -> tuple[list[str], bool]:
    """(a line for each file with overturned tests, whether everything was compared). base.sha is where the change's own
    work starts, so a test another ticket landed since is not this change's."""
    project, lines, compared = base.ctx.project, [], True
    first: list[tuple[str | None, str, list[str]]] = []
    try:
        everything = fair_base.plan(project, base.sha, keep_tests=False)
        edited, read, back = _theirs(project, base.sha, everything)
        if edited:
            # Whole-suite runners read the old tests in _run itself. Only pytest and Go inspect declarations.
            named = any("pytest" in command or command.startswith("go test") for command in commands)
            files = frozenset([*edited, "go.mod"]) if named else frozenset()
            with fair_base.base_view(project, base.sha, files) as view:
                first = _planned(commands, edited, view, project)
                lines += _compared(base, first, timeout, back, everything, failing_units.Trees(view, view, frozenset(edited)),
                                   lambda command, mine: ", ".join(_blamed(base, command, timeout, mine + read)))
        planned, tests = _in_reach(base, commands, read, edited)
        trees = failing_units.Trees(project, project, frozenset(tests))  # the change edits none of these: the tree holds their old text
        ran = {command for _, command, _ in first}  # a runner that takes no path has run whole already
        for run in [run for run in planned if run[1] not in ran]:
            limit = quick_suite.allowed(base.ctx, run[1])
            compared = compared and bool(limit)
            lines += _compared(base, [run], min(timeout, limit), back, everything, trees, lambda *_: _names(read)) if limit else []
    except Exception:  # whatever it is: the verdict stands, and the report says that nobody could compare
        compared = False
    return list(dict.fromkeys(lines)), compared

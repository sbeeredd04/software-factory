"""What a change overturns: earlier tests that passed before it and fail now, read by their old text.

A test the change rewrites no longer objects, and it even earns the pass: red on the base, green on the change. A deleted
one is not named anywhere. So an earlier decision could be undone and nobody was told. After a pass, verify puts every
test file back to its text from before the change, runs the ones the change edits or deletes on the changed code, and
lists the tests that passed on the base and fail now.

It is a list and never a gate: the ticket may ask for exactly this. The report, the pull request and `factory assumed` show
it by number, and the director strikes what was not meant (strike.py). pytest and `go test` name their tests, so a line
names them; any other runner runs whole and the line names the files whose old text fails.
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import facts, failing_units, fair_base, verify_scope
from factory_cli.verify_examples import _Base, _git
from factory_cli.verify_judge import _form, _go_change_commands, _names
from factory_cli.verify_shell import run_shell


class _Unfinished(Exception):
    """A run that did not end, so nothing can be said."""


def _changed_tests(project: Path, sha: str) -> list[str]:
    """The test files of the base that the change edits or deletes."""
    changed = _git(project, "diff", "--name-only", "-z", "--no-renames", "--relative", "--diff-filter=MD", sha, "--")
    return sorted(path for path in changed.split("\0") if facts.is_test(path, project) and not path.startswith(".factory/"))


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


def found(base: _Base, commands: list[str], timeout: int) -> tuple[list[str], bool]:
    """(a line for each file with overturned tests, whether everything was compared). base.sha is where the change's own
    work starts, so a test another ticket landed since is not this change's."""
    project = base.ctx.project
    try:
        files = _changed_tests(project, base.sha)
        if not files:
            return [], True
        everything = fair_base.plan(project, base.sha, keep_tests=False)
        tests = [path for path in everything if fair_base.testish(path, project)]
        lines: list[str] = []
        with fair_base.base_view(project, base.sha, frozenset([*files, "go.mod"])) as view:
            trees = failing_units.Trees(view, view, frozenset(files))
            for kind, command, mine in _planned(commands, files, view, project):
                now = _run(base, kind, command, timeout, tests)
                if now["code"] == 0:
                    continue
                before = _run(base, kind, command, timeout, everything)
                if kind is None:
                    if before["code"] == 0:
                        lines.append(f"an earlier test no longer holds ({', '.join(_blamed(base, command, timeout, mine))})")
                    continue
                units = failing_units.failing(kind, now["output"]) or []
                reasons = failing_units.unexplained(kind, command, units, before["output"], trees) or {}
                lines += _lines(reasons.get(failing_units.PASSES, []) + reasons.get(failing_units.BUILDS, []))
        return list(dict.fromkeys(lines)), True
    except Exception:  # whatever it is: the verdict stands, and the report says that nobody could compare
        return [], False

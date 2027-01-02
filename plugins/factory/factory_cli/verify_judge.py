"""Pure helpers for `factory verify`: change and reproduction files, Go test names, judging a
base and head run, and the outcome of the evidence (split from verify_run.py)."""

from __future__ import annotations

import re
import shlex
from collections.abc import Callable
from pathlib import Path

from factory_cli import (
    assume, facts, failing_units, fair_base, feature_select, findings, lanes, principle_checks, quick_suite, regress, runs,
    tally, unmerged, verify_scope,
)
from factory_cli.common import Context
from factory_cli.verify_examples import _UNRUNNABLE, _Base, _both_green, _git, _item, _judge_pair

_REPRO = "reproduce "
LIMIT_LINES = 5  # added code lines; the smallest change the limits reader was measured on (H50)
_PROMPTS = {"prompt", "prompts"}
_SCRIPTS = (".py", ".sh")  # what runs by itself when the project names no test command
_NO_TEST = "the runner collects no test there: a helper is no test"
_GUIDES = {"agents", "skills"}  # their text files tell a product's own agent what to do; a README there does not
SKIPPED = "skipped"  # on a change test that earned the pass: how many tests of the change its run skipped (say.py)


def _reproduction(project: Path, base_sha: str, ticket: str) -> str | None:
    log = _git(project, "log", "--reverse", "--format=%H%x09%s", f"{base_sha}..HEAD")
    marker = f"{_REPRO}{ticket}"
    for line in log.splitlines():
        if "\t" not in line:
            continue
        sha, subject = line.split("\t", 1)
        if subject.startswith("test(") and marker in subject:
            return sha
    return None


def _commit_files(project: Path, sha: str) -> list[str]:
    out = _git(project, "diff-tree", "--no-commit-id", "--name-only", "--relative", "-r", "-z", sha)
    return [path for path in out.split("\0") if path]


_UNITTEST = "-m unittest"


def _form(command: str, path: str, root: Path | None) -> str | None:
    """How a recorded command runs one test file: aimed at it where the runner takes a path (pytest; go test is aimed at
    the package, in _tries), whole where it takes none, and None where it does not load the file at all, as the runner of
    another language."""
    if not facts.takes(command, path, root):
        return None
    if failing_units.runner(command) == "pytest":
        return verify_scope.aim(command, [path], root) if path.endswith(".py") else None
    if facts.go_test(command):
        return None
    if _UNITTEST in command:
        return command if path.endswith(".py") and (root is None or facts.discovers(command, path, root)) else None
    return command


def _own_path(commands: list[str], path: str) -> list[str]:
    """A test file that no recorded command loads, run by its own path: by unittest where the project runs that, and as a
    script where it names no test command at all."""
    unittest = next((command for command in commands if _UNITTEST in command and path.endswith(".py")), None)
    if unittest:
        return [f"{unittest[:unittest.index(_UNITTEST)]}{_UNITTEST} {shlex.quote(path)}"]
    return [f"{'python3' if path.endswith('.py') else 'sh'} {shlex.quote(path)}"] if not commands and path.endswith(_SCRIPTS) else []


def _tries(commands: list[str], files: list[str], root: Path | None = None) -> dict[str, list[str]]:
    """For each test file among files, the commands to try on it one after the other (_tried): every recorded command in the
    form that runs the file, the aimed ones first, or the file by its own path when none loads it. None at all: nothing
    can run it."""
    tests = [path for path in files if facts.is_test(path, root)]
    packages: dict[str, list[str]] = {}
    for path in tests if any(facts.go_test(command) for command in commands) else []:
        if path.endswith(".go"):
            packages.setdefault(Path(path).parent.as_posix(), []).append(path)
    found = {}
    for path in tests:
        forms = [(command, _form(command, path, root)) for command in commands]
        aimed = _go_change_commands(packages.get(Path(path).parent.as_posix(), []) if path.endswith(".go") else [], root)
        aimed += [form for command, form in forms if form and form != command]
        found[path] = [*aimed, *(form for command, form in forms if form == command)] or _own_path(commands, path)
    return found


def _unrun(tries: dict[str, list[str]], check: str, root: Path | None, commands: list[str]) -> list[dict]:
    """What to say of the test files that nothing can run. One whose name makes it a test fails the check: it may be red.
    A file that only lies in a test folder may be a helper, so it is named and earns nothing. The message names the step
    that is the agent's own: recording a command writes a protected file, and verify would park on it."""
    missed = [path for path, forms in tries.items() if not forms]
    named = [path for path in missed if facts.named_test(path, root)]
    rest = [path for path in missed if path not in named]
    how = ("no recorded test command runs {}{}. Recording one (factory config set-checks --test) changes the checks, so it is the"
           f" director's and parks this run; your own way on is a test in a file that a recorded command runs ({', '.join(commands) or 'none is recorded'})")
    return ([_item(check, "", "fail", how.format(", ".join(named[:3]), ", and it cannot be run by its own path"))] if named else []) \
        + ([_item(check, "", "skipped", how.format(", ".join(rest[:3]), ""))] if rest else [])


def _tried(tries: dict[str, list[str]], judge: Callable[[str], dict | None]) -> list[dict]:
    """Each file has an answer of its own: its commands are tried until one shows it red before and green on the change.
    That one counts for the file, beside every run that was red on the change, which no other command takes back; where
    none shows it, all that were tried count. A command is judged once; judge gives None for a run that was judged with another."""
    judged: dict[str, dict | None] = {}
    kept: dict[str, dict | None] = {}
    for commands in tries.values():
        tried: list[str] = []
        for command in commands:
            if command not in judged:
                judged[command] = judge(command)
            tried.append(command)
            if (judged[command] or {}).get("result") == "pass":
                tried = [run for run in tried if run == command or (judged[run] or {}).get("result") in ("fail", "error")]
                break
        kept.update((command, judged[command]) for command in tried)
    return [entry for entry in kept.values() if entry]


# Functions `go test -run` selects in a _test.go file. TestMain sets up a package; it is not a test.
_GO_TEST_FUNC = re.compile(r"^func\s+((?:Test|Example|Fuzz)\w*)\s*\(", re.MULTILINE)


def _go_test_names(path: Path) -> list[str]:
    """The test functions a _test.go file declares; empty when it declares none or cannot be read."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return [name for name in _GO_TEST_FUNC.findall(text) if name != "TestMain"]


def _go_change_commands(tests: list[str], root: Path | None) -> list[str]:
    """One `go test` per package, run only for the test functions the changed files declare.

    A package runs whole when one of its changed files declares no test function, or when the
    files cannot be read (no root): a red test elsewhere in the package then decides the result.
    """
    packages: dict[str, list[str] | None] = {}
    for path in tests:
        parent = Path(path).parent.as_posix()
        package = "./" if parent == "." else f"./{parent}"
        names = _go_test_names(root / path) if root is not None and path.endswith(".go") else []
        known = packages.get(package, [])
        packages[package] = None if not names or known is None else sorted({*known, *names})
    commands = []
    for package, names in packages.items():
        if names:
            commands.append(shlex.join(["go", "test", "-count=1", "-run", f"^({'|'.join(names)})$", package]))
        else:
            commands.append(f"go test -count=1 {package}")
    return commands


def _go_whole(command: str) -> str | None:
    """The whole-package command behind a narrowed Go change test; None for any other command."""
    try:
        tokens = shlex.split(command)
    except ValueError:
        return None
    if len(tokens) == 6 and tokens[:4] == ["go", "test", "-count=1", "-run"]:
        return f"go test -count=1 {tokens[5]}"
    return None


Runner = Callable[[str], dict]


def _change_tests(project: Path, base_sha: str, lay: frozenset[str] = frozenset()) -> list[str]:
    """Test files the change adds or edits, working tree against the base, factory state left out, and so are those in lay."""
    return [path for path in fair_base.changed_paths(project, base_sha)
            if path not in lay and facts.is_test(path, project) and (project / path).is_file()]


def _lay_there(base: _Base) -> frozenset[str]:
    """The test files that lay in the tree untracked when the run began and hold the same now, committed since or not. They
    are no tests of its change: where the base has no such module at all, an old test of it is red there whatever the run did."""
    created = next((entry for entry in (runs.load(base.ctx, base.ticket) or {}).get("history") or []
                    if entry.get("event") == "created"), {})
    before = (created.get("detail") or {}).get("lay_there") or {}
    return frozenset(path for path, digest in before.items() if facts.sha256(base.ctx.project / path) == digest)


def _own_tests(base: _Base) -> list[str]:
    """The test files of the run's own change."""
    return _change_tests(base.ctx.project, base.sha, _lay_there(base))


def _judge_change(command: str, base: dict, head: dict, whole_suite: bool = False) -> dict:
    """A change test must pass on the change. It discriminates only when it fails on the base, and a test passes on the
    change that did not before (tally.unearned): a run in which every test was skipped is green too.

    A whole suite that fails on both sides says nothing about the changed files: inconclusive.
    """
    if base["result"] == "error" or head["result"] == "error":
        return _item("change-test", command, "error", f"base {base['detail']}; change {head['detail']}")
    if _collects_none(command, head):
        return _item("change-test", command, "skipped", _NO_TEST)
    if head["code"] != 0 and base["code"] != 0 and whole_suite:
        return _item(
            "change-test", command, "inconclusive",
            f"the whole suite fails on the base too and the runner cannot be aimed at the changed"
            f" test files (base exit {base['code']}, change exit {head['code']}): {head['detail']}",
        )
    if head["code"] != 0:
        return _item(
            "change-test", command, "fail",
            f"fails on the change (base exit {base['code']}, change exit {head['code']}): {head['detail']}",
        )
    if base["code"] == 0:
        return _both_green("change-test", command, base, head, "passes on the base too; not discrimination")
    unearned = tally.unearned(base, head, same_tests=True)  # the base side keeps the test files of the change
    if unearned:
        return _item("change-test", command, "skipped", f"{unearned}; not discrimination")
    skipped = 0 if whole_suite else (tally.of(head) or tally.Tally(0, 0, 0)).skipped  # of a whole suite, nobody knows whose
    earned = _item("change-test", command, "pass", f"base exit {base['code']}; change exit 0" + f", {skipped} skipped" * bool(skipped))
    return {**earned, SKIPPED: skipped} if skipped else earned


def _names_no_test(command: str, commands: list[str], head: dict) -> str | None:
    """The recorded pytest command, when its run aimed at one file is red and names no failing test: something that counts
    the whole run may have failed it, such as a coverage threshold, and only the whole run can say (verify_run._sides)."""
    recorded = next((entry for entry in commands if facts.names_pytest(entry)), None)
    aimed = recorded and command != recorded and failing_units.runner(command) == "pytest"
    red = head["code"] not in (0, None, quick_suite.NO_TESTS)
    return recorded if aimed and red and not failing_units.failing("pytest", head.get("output", "")) else None


def _collects_none(command: str, head: dict) -> bool:
    """pytest, and unittest from Python 3.12 on, end with 5 on a file that holds no test, such as a helper named like one: that
    is no failure of the change."""
    return head["code"] == quick_suite.NO_TESTS and (facts.names_pytest(command) or _UNITTEST in command)


def _repro_judge(command: str, before: dict, after: dict) -> dict:
    if _collects_none(command, after):
        return _item("bug-repro", command, "skipped", _NO_TEST)
    return _judge_pair("bug-repro", command, before, after, "before the fix")


def _names(units: list[str]) -> str:
    shown = ", ".join(unit if len(unit) <= 100 else unit[:97] + "..." for unit in units[:3])
    return shown + (f" and {len(units) - 3} more" if len(units) > 3 else "")


def _change_files(project: Path) -> frozenset[str]:
    """The change's files: tracked or untracked, never git-ignored."""
    listed = _git(project, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return frozenset(path for path in listed.split("\0") if path)


def _judge_units(key: str, command: str, base: dict, head: dict, side: _Base, files: frozenset[str]) -> dict | None:
    """A red test check on a red base: fail for each failing test the base run does not explain.

    Both sides are whole runs of the configured command. None leaves the whole-command
    comparison, which is inconclusive when the base is red too.
    """
    if key != "test" or base["code"] != 1:
        return None
    kind = failing_units.runner(command)
    units = failing_units.failing(kind, head.get("output", "")) if kind else None
    if not units:
        return None
    project = side.ctx.project
    with fair_base.base_view(project, side.sha, files) as view:
        trees = failing_units.Trees(view, project, files)
        found = failing_units.unexplained(kind, command, units, base.get("output", ""), trees)
    if not found:
        return None
    parts = [f"{phrase}: {_names(found[reason])}" for reason, phrase in failing_units.PHRASES.items() if reason in found]
    detail = head["detail"] or f"exit {head['code']}"
    return _item(key, command, "fail", "; ".join(parts) + f" (whole run on each side, change exit {head['code']}): {detail}")


def _judge_configured(key: str, command: str, base: dict, head: dict) -> dict:
    """A configured check that fails on the change: a regression if it passes on the base.

    Red on both sides is inconclusive: neither a pass nor a fail, and never discrimination. A base
    run that does not finish leaves the failure standing.
    """
    detail = head["detail"] or f"exit {head['code']}"
    if base["result"] == "error":
        return _item(
            key, command, "fail",
            f"fails on the change; the base run did not finish ({base['detail']}): {detail}",
        )
    if base["code"] == 0:
        empty = tally.empty_reason(base) if key == "test" else None
        state = f"base exit 0 ({empty})" if empty else "passes on the base"
        return _item(key, command, "fail", f"{state}, fails on the change (exit {head['code']}): {detail}")
    return _item(
        key, command, "inconclusive",
        f"fails on the base too (base exit {base['code']}, change exit {head['code']}): {detail}",
    )


def _regression(ctx: Context, ticket: str, timeout: int, base: _Base) -> list[dict]:
    """T1: every other frozen ticket's examples, on the change, whoever built that ticket and whether a run here says so. A
    lock mismatch fails, and so does a red one that is green on the base. A ticket that landed after this checkout was cut
    is skipped; land checks it on the merge."""
    active, pending = regress.partition(ctx, exclude=(ticket,))
    bad = regress.mismatched(ctx, active + pending)
    if bad:
        return [_item("regress-lock", "factory regress", "fail", "; ".join(bad))]
    inside, later = lanes.split_landed(ctx, active)
    skipped = [_item(f"{regress.PREFIX}{t}", "", "skipped", "landed after this checkout was cut; land runs it")
               for t in later]
    return skipped + regress.run_cases(ctx, inside, timeout, base, pending)


def _earned(evidence: list[dict]) -> bool:
    """Whether some check failed on the base and passed on the change."""
    return any(
        item["result"] == "pass" and item["check"] not in ("test", "suite", "lint", "verify-lock")
        and not item["check"].startswith((regress.PREFIX, feature_select.PREFIX, principle_checks.PREFIX, findings.PREFIX))
        for item in evidence
    )


def _needs_discrimination(evidence: list[dict]) -> bool:
    """A pass is earned only by a check that failed on the base and passed on the change."""
    if any(item["result"] in ("fail", "error") and item["detail"] != _UNRUNNABLE for item in evidence):
        return False
    return not _earned(evidence)


def _outcome(evidence: list[dict]) -> str:
    if any(item["check"] == "verify-lock" and item["result"] == "fail" for item in evidence):
        return "mismatch"
    results = [item["result"] for item in evidence]
    if "error" in results:
        return "environment"
    if "fail" in results:
        return "fail"
    return "pass"


def _holds_limits(path: str, root: Path) -> bool:
    """Product code, or a prompt: what a product tells its own agent limits it too. Tests, docs and data do not count."""
    where = Path(path)
    folders = {part.lower() for part in where.parts[:-1]}
    guide = where.suffix.lower() in (".md", ".mdx", ".txt") and where.stem.lower() != "readme"
    return bool(folders & _PROMPTS or (folders & _GUIDES and guide) or where.suffix.lower() in facts.CODE) and not fair_base.testish(path, root)


def _limits(ctx: Context, record: dict) -> tuple[str, str]:
    """(advisory, the commit the change's own lines start from) when it adds enough to hold a limit or the run's list
    is from before this verdict, else (skipped, ""). Advisory too when git cannot show the change: a needless question
    costs one reader, a crash here the verdict."""
    start = record["base_sha"]
    try:
        start = unmerged.own_start(ctx, record)
        added = sum(1 for path, _line, text in principle_checks.added_lines(ctx.project, start, renames=True)
                    if text.strip() and _holds_limits(path, ctx.project))
    except Exception:  # whatever it is: the verdict is on the run already
        return "advisory", start
    return ("advisory", start) if added >= LIMIT_LINES or assume.outdated(record) else ("skipped", "")

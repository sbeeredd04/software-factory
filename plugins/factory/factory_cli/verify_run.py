"""`factory verify`: blocking gate. Lock, fail-on-base, project checks, then the verdict.

A project check that fails on the change runs again, whole, on the base. Red there too is
`inconclusive`: listed in the result, never a pass, never discrimination. The exception is a
pytest or `go test` run whose base run reached its end: a test that fails on the change and that
the base run records as passed, or that is not on the base, is a regression (see failing_units).

The same command runs against the base tree and the change. An example that passes on
the base does not discriminate: the verdict is fail, and the example file is left
alone. The reviewer is not invoked. The result says when a reviewer would be advisory.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path

from factory_cli import config, example_files, failing_units, regress, runs, tickets, tier
from factory_cli.verify_brief import park_brief, verdict_brief
from factory_cli.common import Context, FactoryError

# Frozen examples are small scripts. A minute is enough; a hang is environment,
# not a backgrounded command. Project checks use checks.timeout_seconds (default 15 min).
EXAMPLE_TIMEOUT = 60
_HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")
_REPRO = "reproduce "


def _timeout(ctx: Context, override: int | None) -> int:
    if override is not None:
        if override <= 0:
            raise FactoryError("invalid_timeout", "--timeout must be a positive number of seconds")
        return override
    raw = config.load(ctx).get("checks", {}).get("timeout_seconds", 900)
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise FactoryError("corrupt_config", "checks.timeout_seconds must be an integer") from exc
    if value <= 0:
        raise FactoryError("corrupt_config", "checks.timeout_seconds must be positive")
    return value


def _clip(text: str) -> str:
    """At most 240 characters: the start, then the end, where runners name what failed."""
    text = " ".join(_HOME.sub("/…", text or "").split())
    return text if len(text) <= 240 else f"{text[:80]} ... {text[-155:]}"


def _git(project: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project), *args], capture_output=True, text=True, errors="surrogateescape",
            check=True,
        )
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "").strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail}") from exc
    return proc.stdout


def _kill(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        proc.kill()
    try:
        proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def run_shell(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """Run one command. Timeout and a missing shell are errors, not failures of the change."""
    proc = subprocess.Popen(
        command,
        cwd=cwd,
        shell=True,
        executable="/bin/sh",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
        env=env,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill(proc)
        return {"result": "error", "code": None, "detail": f"timeout after {timeout}s"}
    code = proc.returncode
    output = "\n".join(part for part in (out, err) if part)
    if code == 0:
        return {"result": "pass", "code": 0, "detail": _clip(err or out), "output": output}
    return {"result": "fail", "code": code, "detail": _clip(err or out) or f"exit {code}", "output": output}


@contextmanager
def _worktree(project: Path, sha: str) -> Iterator[Path]:
    """A detached checkout of sha, removed on the way out."""
    tmp = Path(tempfile.mkdtemp(prefix="factory-verify-"))
    added = False
    try:
        _git(project, "worktree", "add", "--detach", str(tmp), sha)
        added = True
        yield tmp
    finally:
        if added:
            subprocess.run(
                ["git", "-C", str(project), "worktree", "remove", "--force", str(tmp)],
                capture_output=True, check=False,
            )
            subprocess.run(
                ["git", "-C", str(project), "worktree", "prune"],
                capture_output=True, check=False,
            )
        shutil.rmtree(tmp, ignore_errors=True)


def _overlay_examples(ctx: Context, ticket: str, tree: Path) -> None:
    """Copy the current frozen examples onto a tree that does not have them yet."""
    source = tickets.ticket_dir(ctx, ticket) / tickets.EXAMPLES
    if not source.is_dir():
        return
    dest = tree / ".factory" / "tickets" / ticket / tickets.EXAMPLES
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, dest, dirs_exist_ok=True)


def _example_command(ctx: Context, path: Path) -> str | None:
    """The command named on the first `run:` comment line, or a direct run of a script."""
    lines = example_files.lines(path, tickets.NO_REJECT)
    if lines is None:
        return None
    if example_files.has_run_line(lines):
        return example_files.directive(lines[0], "run")
    if path.suffix == ".md":
        return None
    rel = path.relative_to(ctx.project).as_posix()
    if path.suffix == ".sh" or os.access(path, os.X_OK):
        return f"sh {rel}"
    if path.suffix == ".py":
        return f"python3 {rel}"
    return None


def example_command(ctx: Context, path: Path) -> str | None:
    return _example_command(ctx, path)


def _item(check: str, command: str, result: str, detail: str) -> dict:
    return {"check": check, "command": command, "result": result, "detail": detail}


item = _item


def _both(command: str, base: Path, head: Path, timeout: int) -> tuple[dict, dict]:
    return run_shell(command, base, timeout), run_shell(command, head, timeout)


def run_example(path: Path, command: str, tree: Path, timeout: int) -> dict:
    """One frozen example on one tree, placed at its `at:` path when it names one."""
    place = example_files.place(path, tickets.NO_REJECT)
    if place is None:
        return run_shell(command, tree, timeout)
    problem = example_files.bad_place(place, (tree,))
    if problem is not None:
        return {"result": "error", "detail": problem, "code": None}
    with example_files.placed(tree, place, path.read_bytes()):
        return run_shell(command, tree, timeout)


def _judge_pair(check: str, command: str, base: dict, head: dict, before: str) -> dict:
    """Fail when the base side passes or the change side does not. Do not edit the example."""
    if base["result"] == "error" or head["result"] == "error":
        detail = f"{before} {base['detail']}; change {head['detail']}"
        return _item(check, command, "error", detail)
    if base["code"] == 0:
        return _item(
            check, command, "fail",
            f"passes on the base; does not discriminate (base exit 0, change exit {head['code']})",
        )
    if head["code"] != 0:
        return _item(
            check, command, "fail",
            f"fails on the change (base exit {base['code']}, change exit {head['code']})",
        )
    return _item(check, command, "pass", f"base exit {base['code']}; change exit 0")


_UNRUNNABLE = (
    "frozen example verify cannot run: its first line is not '# run:', '// run:' or '-- run:'"
    " and it is not .py, .sh or executable. Examples cannot change after freeze, so park and"
    " ask for a new intent entry and intake"
)


def _is_example(path: Path) -> bool:
    """accept-*, reject-*, accept_* or reject_*; NO_REJECT.md and helper files are not examples."""
    return path.name.startswith(("accept-", "reject-", "accept_", "reject_"))


def _frozen_examples(ctx: Context, ticket: str, base_sha: str, timeout: int) -> list[dict]:
    folder = tickets.ticket_dir(ctx, ticket) / tickets.EXAMPLES
    if not folder.is_dir():
        return []
    files = [
        path for path in sorted(folder.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    ]
    runnable = [(path, _example_command(ctx, path)) for path in files]
    evidence = [
        _item(path.relative_to(ctx.project).as_posix(), "", "fail", _UNRUNNABLE)
        for path, command in runnable if command is None and _is_example(path)
    ]
    if not any(command for _path, command in runnable):
        return evidence
    with _worktree(ctx.project, base_sha) as tree:
        _overlay_examples(ctx, ticket, tree)
        for path, command in runnable:
            rel = path.relative_to(ctx.project).as_posix()
            if command is None:
                if not _is_example(path):
                    evidence.append(_item(rel, "", "skipped", "no runnable command"))
                continue
            place = example_files.place(path, tickets.NO_REJECT)
            problem = place and example_files.bad_place(place, (tree, ctx.project))
            if problem:
                evidence.append(_item(rel, command, "error", problem))
                continue
            base = run_example(path, command, tree, timeout)
            head = run_example(path, command, ctx.project, timeout)
            evidence.append(_judge_pair(rel, command, base, head, "base"))
    return evidence


def _testish(path: str) -> bool:
    name = Path(path).name
    if name.startswith(("test_", "accept-", "reject-")):
        return True
    if name.endswith(("_test.py", "_test.go", ".test.js", ".test.ts", "_spec.py", ".spec.js")):
        return True
    return any(part in {"test", "tests", "__tests__", "spec", "specs"} for part in Path(path).parts)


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
    out = _git(project, "diff-tree", "--no-commit-id", "--name-only", "-r", sha)
    return [line for line in out.splitlines() if line]


def _repro_commands(commands: list[str], files: list[str], root: Path | None = None) -> list[str]:
    tests = [path for path in files if _testish(path)]
    if commands:
        cmd = commands[0]
        if "pytest" in cmd and tests:
            return [f"{cmd} {path}" for path in tests]
        if cmd.startswith("go test") and tests:
            return _go_change_commands(tests, root)
        return [cmd]
    return [f"python3 {path}" if path.endswith(".py") else f"sh {path}" for path in tests]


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


def _has_go(tree: Path, package: str) -> bool:
    folder = tree / package
    return folder.is_dir() and any(folder.glob("*.go"))


def _lazy_tree(stack: ExitStack, project: Path, sha: str) -> Callable[[], Path]:
    """A clean checkout of sha, made on first use and removed when the stack closes."""
    held: list[Path] = []

    def get() -> Path:
        if not held:
            held.append(stack.enter_context(_worktree(project, sha)))
        return held[0]

    return get


def _narrowed(
    check: str, command: str, whole: str, base: Path, head: Path, clean: Callable[[], Path],
    timeout: int, judge: Callable[[str, dict, dict], dict],
) -> dict:
    """Judge a narrowed Go change test, once exit codes show the package's other tests allow it.

    The package also runs whole on the change. Green there: the narrowed result stands, unless the
    narrowed run fails alone (a test that needs an earlier one), when the package is judged whole on
    both sides, as before narrowing. Red there while the narrowed run passed: the package runs whole
    on a clean checkout of the base, without the changed tests, which are red on the overlaid base by
    design. Green or missing on that clean base is a fail; red there too, the narrowed result stands.
    """
    before, after = _both(command, base, head, timeout)
    if before["result"] == "error" or after["result"] == "error":
        return judge(command, before, after)
    head_whole = run_shell(whole, head, timeout)
    if head_whole["result"] == "error":
        return _item(check, whole, "error", f"change {head_whole['detail']}")
    if after["code"] != 0:
        if head_whole["code"] == 0:
            return judge(whole, run_shell(whole, base, timeout), head_whole)
        return judge(command, before, after)
    if head_whole["code"] == 0:
        return judge(command, before, after)
    tree = clean()
    detail, code = head_whole["detail"], head_whole["code"]
    if not _has_go(tree, whole.rsplit(" ", 1)[1]):
        return _item(check, whole, "fail", f"fails on the change, run whole, and is not on the base (exit {code}): {detail}")
    base_whole = run_shell(whole, tree, timeout)
    if base_whole["result"] == "error":
        return _item(
            check, whole, "fail",
            f"fails on the change, run whole; the base run did not finish ({base_whole['detail']}): {detail}",
        )
    if base_whole["code"] == 0:
        return _item(
            check, whole, "fail",
            f"passes on the base, fails on the change, run whole (base exit 0, change exit {code}): {detail}",
        )
    return judge(command, before, after)


# Files a test runner collects by name. A data file under tests/ is not a test to run.
_TEST_FILE = re.compile(
    r"(?:(?:^|/)test_[^/]*\.py|_test\.(?:py|go)|\.(?:test|spec)\.[cm]?[jt]sx?|_spec\.(?:py|rb))\Z"
)


def _change_tests(project: Path, base_sha: str) -> list[str]:
    """Test files the change adds or edits, working tree against the base, factory state left out."""
    tracked = _git(project, "diff", "--name-only", "--no-renames", "--diff-filter=AM", base_sha, "--")
    untracked = _git(project, "ls-files", "--others", "--exclude-standard")
    paths = {line for line in f"{tracked}\n{untracked}".splitlines() if line}
    return sorted(
        path for path in paths
        if _TEST_FILE.search(path) and not path.startswith(".factory/")
    )


def _judge_change(command: str, base: dict, head: dict, whole_suite: bool = False) -> dict:
    """A change test must pass on the change. It discriminates only when it fails on the base.

    A whole suite that fails on both sides says nothing about the changed files: inconclusive.
    """
    if base["result"] == "error" or head["result"] == "error":
        return _item("change-test", command, "error", f"base {base['detail']}; change {head['detail']}")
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
        return _item("change-test", command, "skipped", "passes on the base too; not discrimination")
    return _item("change-test", command, "pass", f"base exit {base['code']}; change exit 0")


def _change_test_evidence(
    ctx: Context, base_sha: str, commands: list[str], timeout: int, head_runs: dict[str, dict],
) -> list[dict]:
    """Run the tests the change adds or edits on the base, with those files overlaid, and on the change.

    A planned command equal to a configured one that names none of the changed files is the whole
    suite; its change-side run is kept in head_runs so the configured check does not run it again.
    """
    files = _change_tests(ctx.project, base_sha)
    planned = _repro_commands(commands, files, ctx.project) if commands else [
        f"python3 {path}" for path in files if path.endswith(".py")
    ]
    if not files or not planned:
        return []
    evidence = []
    with _worktree(ctx.project, base_sha) as tree, ExitStack() as stack:
        for path in files:
            dest = tree / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ctx.project / path, dest)
        clean = _lazy_tree(stack, ctx.project, base_sha)
        for command in planned:
            whole = _go_whole(command)
            if whole:
                evidence.append(_narrowed(
                    "change-test", command, whole, tree, ctx.project, clean, timeout, _judge_change,
                ))
                continue
            before, after = _both(command, tree, ctx.project, timeout)
            whole_suite = command in commands and not any(path in command for path in files)
            if whole_suite:
                head_runs[command] = after
            evidence.append(_judge_change(command, before, after, whole_suite))
    return evidence


def _bug_repro(
    ctx: Context, ticket: str, base_sha: str, commands: list[str], timeout: int,
    have_examples: bool,
) -> list[dict]:
    try:
        kind = tickets.meta(ctx, ticket)["kind"]
    except FactoryError:
        return []
    if kind != "bug":
        return []
    sha = _reproduction(ctx.project, base_sha, ticket)
    if sha is None:
        if have_examples:
            return [_item("bug-repro", "", "skipped", "frozen examples are the discriminating check")]
        return [_item("bug-repro", "", "fail", "no reproduction commit")]
    files = _commit_files(ctx.project, sha)
    leaked = [path for path in files if not _testish(path)]
    evidence = []
    if leaked:
        evidence.append(_item(
            "bug-repro", "", "fail",
            "reproduction commit changes non-test files: " + ", ".join(leaked[:5]),
        ))
    planned = _repro_commands(commands, files)
    if not planned:
        evidence.append(_item("bug-repro", "", "fail", "reproduction commit adds no test to run"))
        return evidence
    with _worktree(ctx.project, sha) as tree, ExitStack() as stack:
        clean = _lazy_tree(stack, ctx.project, base_sha)
        for command in _repro_commands(commands, files, tree):
            whole = _go_whole(command)
            if whole:
                evidence.append(_narrowed("bug-repro", command, whole, tree, ctx.project, clean, timeout, _repro_judge))
                continue
            before, after = _both(command, tree, ctx.project, timeout)
            evidence.append(_repro_judge(command, before, after))
    return evidence


def _repro_judge(command: str, before: dict, after: dict) -> dict:
    return _judge_pair("bug-repro", command, before, after, "before the fix")


def _configured(
    ctx: Context, key: str, timeout: int, base_sha: str, head_runs: dict[str, dict],
) -> list[dict]:
    """Run each configured command on the change. One that fails runs again on base_sha."""
    checks = config.load(ctx).get("checks", {})
    commands = checks.get(key, []) if isinstance(checks, dict) else []
    if not isinstance(commands, list):
        commands = []
    commands = [cmd for cmd in commands if isinstance(cmd, str) and cmd.strip()]
    if not commands:
        return [_item(key, "", "skipped", "no command is configured")]
    evidence: list[dict] = []
    failed: list[tuple[int, str, dict]] = []
    for command in commands:
        outcome = head_runs.get(command) or run_shell(command, ctx.project, timeout)
        detail = outcome["detail"] or f"exit {outcome['code']}"
        if outcome["result"] == "error":
            evidence.append(_item(key, command, "error", detail))
        elif outcome["code"] == 0:
            evidence.append(_item(key, command, "pass", detail))
        else:
            failed.append((len(evidence), command, outcome))
            evidence.append(_item(key, command, "fail", detail))
    if failed:
        with _worktree(ctx.project, base_sha) as tree:
            for index, command, outcome in failed:
                base = _base_run(key, command, tree, timeout)
                judged = _judge_units(key, command, base, outcome, tree, ctx.project)
                evidence[index] = judged or _judge_configured(key, command, base, outcome)
    return evidence


def _base_run(key: str, command: str, tree: Path, timeout: int) -> dict:
    """The base run of a failing check. For a test runner failing_units reads, it also lists passes.

    The flag goes on the command line (failing_units.base_command), so no process a test starts
    inherits it. A flagged run that exits with anything but 0 or 1 may be the runner refusing the
    flag (pytest -p no:terminal has no -r): the command then runs again as configured, and that run
    is the base.
    """
    kind = failing_units.runner(command) if key == "test" else None
    flagged = failing_units.base_command(kind, command) if kind else command
    base = run_shell(flagged, tree, timeout)
    if flagged != command and base["result"] != "error" and base["code"] not in (0, 1):
        return run_shell(command, tree, timeout)
    return base


def _names(units: list[str]) -> str:
    shown = ", ".join(unit if len(unit) <= 100 else unit[:97] + "..." for unit in units[:3])
    return shown + (f" and {len(units) - 3} more" if len(units) > 3 else "")


def _change_files(project: Path) -> frozenset[str]:
    """The change's files: tracked or untracked, never git-ignored."""
    listed = _git(project, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return frozenset(path for path in listed.split("\0") if path)


def _judge_units(key: str, command: str, base: dict, head: dict, tree: Path, project: Path) -> dict | None:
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
    trees = failing_units.Trees(tree, project, _change_files(project))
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
        return _item(
            key, command, "fail",
            f"passes on the base, fails on the change (exit {head['code']}): {detail}",
        )
    return _item(
        key, command, "inconclusive",
        f"fails on the base too (base exit {base['code']}, change exit {head['code']}): {detail}",
    )


def _regression(ctx: Context, ticket: str, timeout: int) -> list[dict]:
    """T1: every other shipped ticket's frozen examples, on the change. A lock mismatch fails."""
    active, _pending = regress.partition(ctx, exclude=(ticket,))
    bad = regress.mismatched(ctx, active)
    if bad:
        return [_item("regress-lock", "factory regress", "fail", "; ".join(bad))]
    return regress.run_cases(ctx, active, timeout)


def _needs_discrimination(evidence: list[dict]) -> bool:
    """A pass is earned only by a check that failed on the base and passed on the change."""
    if any(item["result"] in ("fail", "error") and item["detail"] != _UNRUNNABLE for item in evidence):
        return False
    return not any(
        item["result"] == "pass" and item["check"] not in ("test", "lint", "verify-lock")
        and not item["check"].startswith(regress.PREFIX)
        for item in evidence
    )


def _outcome(evidence: list[dict]) -> str:
    if any(item["check"] == "verify-lock" and item["result"] == "fail" for item in evidence):
        return "mismatch"
    results = [item["result"] for item in evidence]
    if "error" in results:
        return "environment"
    if "fail" in results:
        return "fail"
    return "pass"


def _reviewer(stored: str) -> str:
    return "advisory" if stored in ("medium", "high") else "skipped"


def _park_for_tier(ctx: Context, ticket: str, session: str, reasons: list[str], stored: str) -> dict:
    question = (
        "The diff raised this run to tier high ("
        + "; ".join(reasons)[:400]
        + "). Approve the plan before build continues, or say to rescope."
    )
    record = runs.advance(ctx, ticket, "parked", session, "re-tier after the diff", question)
    return {
        "brief": park_brief(ticket, session, question),
        "ticket": ticket, "session": session, "verdict": None, "phase": record["phase"],
        "tier": stored, "reviewer": _reviewer(stored), "escalated": True,
        "reasons": reasons, "inconclusive": [], "evidence": [],
    }


def verify(ctx: Context, ticket: str, session: str, timeout: int | None) -> dict:
    """Run the gate to completion and write the verdict. Blocks; no subagent."""
    ticket = runs._check_ticket(ticket)
    project_timeout = _timeout(ctx, timeout)
    example_timeout = min(EXAMPLE_TIMEOUT, project_timeout)
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'; run `factory begin` first")
    runs._check_session(ctx, ticket, session)
    if record["phase"] not in ("build", "verify"):
        raise FactoryError(
            "wrong_phase",
            f"run '{ticket}' is in {record['phase']}; factory verify runs from build, after the edit",
        )
    tier_result = tier.compute(ctx, ticket)
    record = runs.load(ctx, ticket) or record
    if (
        record["phase"] == "build"
        and record.get("tier") == "high"
        and not runs.approved(record)
    ):
        return _park_for_tier(ctx, ticket, session, list(tier_result["reasons"]), record["tier"])
    if record["phase"] == "build":
        record = runs.advance(ctx, ticket, "verify", session, "factory verify", None)

    evidence: list[dict] = []
    try:
        lock = tickets.verify(ctx, ticket)
    except FactoryError as exc:
        if exc.code != "no_lock":
            raise
        evidence.append(_item("verify-lock", f"factory verify-lock {ticket}", "skipped", "no examples.lock"))
        lock = {"ok": True}
    if not lock["ok"]:
        mismatches = ", ".join(
            f"{item.get('path')} {item.get('reason')}" for item in lock.get("mismatches", [])
        )
        evidence.append(_item("verify-lock", f"factory verify-lock {ticket}", "fail", mismatches or "mismatch"))
        return _finish(ctx, ticket, session, "mismatch", evidence, list(tier_result["reasons"]))

    base_sha = record.get("base_sha")
    if not isinstance(base_sha, str):
        raise FactoryError("invalid_base", f"run '{ticket}' has no base_sha")
    examples = _frozen_examples(ctx, ticket, base_sha, example_timeout)
    evidence.extend(examples)
    test_commands = [
        cmd for cmd in config.load(ctx).get("checks", {}).get("test", [])
        if isinstance(cmd, str)
    ]
    ran_example = any(
        item["check"] not in ("verify-lock",) and item["command"] and item["result"] != "skipped"
        for item in examples
    )
    evidence.extend(_regression(ctx, ticket, example_timeout))
    evidence.extend(_bug_repro(
        ctx, ticket, base_sha, test_commands, example_timeout, have_examples=ran_example,
    ))
    head_runs: dict[str, dict] = {}
    evidence.extend(_change_test_evidence(ctx, base_sha, test_commands, project_timeout, head_runs))
    if _needs_discrimination(evidence):
        evidence.append(_item(
            "discriminate", "", "fail",
            "no frozen example, reproduction commit or change test failed on the base and passed"
            " on the change",
        ))
    evidence.extend(_configured(ctx, "test", project_timeout, base_sha, head_runs))
    evidence.extend(_configured(ctx, "lint", project_timeout, base_sha, {}))
    return _finish(ctx, ticket, session, _outcome(evidence), evidence, list(tier_result["reasons"]))


def _finish(ctx: Context, ticket: str, session: str, outcome: str, evidence: list[dict], reasons: list[str]) -> dict:
    path: str | None = None
    try:
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", prefix="factory-evidence-", delete=False)
        path = handle.name
        with handle:
            json.dump(evidence, handle)
        record = runs.verdict(ctx, ticket, session, outcome, path)
    finally:
        if path is not None:
            Path(path).unlink(missing_ok=True)
    stored = record.get("tier", "low")
    inconclusive = [
        f"{item['check']}: {item['command']}" for item in evidence if item["result"] == "inconclusive"
    ]
    return {
        "brief": verdict_brief(ticket, session, outcome, record, evidence),
        "ticket": ticket, "session": session, "verdict": outcome, "phase": record["phase"],
        "tier": stored, "reviewer": _reviewer(stored), "escalated": False,
        "reasons": reasons, "inconclusive": inconclusive, "evidence": evidence,
    }


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    return verify(ctx, args.ticket, args.session, args.timeout)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `verify ID --session S`."""
    parser = sub.add_parser(
        "verify",
        help="block, run the lock, examples and checks, and write the verdict",
    )
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--timeout", type=int, help="seconds for each project check; default checks.timeout_seconds")
    parser.set_defaults(func=_handle)

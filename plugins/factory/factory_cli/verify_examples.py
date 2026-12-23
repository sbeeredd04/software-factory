"""The base side and frozen examples for `factory verify` (split from verify_run.py)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from factory_cli import (
    config, example_files, fair_base, retire, tickets,
)
from factory_cli.verify_shell import item, run_shell
from factory_cli.common import Context, FactoryError

# Frozen examples are small scripts. A minute is enough; a hang is environment,
# not a backgrounded command. Project checks use checks.timeout_seconds (default 15 min).
EXAMPLE_TIMEOUT = 60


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


class _Base:
    """The base side of every comparison: one command at a time on the fair base."""

    def __init__(self, ctx: Context, ticket: str, sha: str) -> None:
        self.ctx, self.ticket, self.sha = ctx, ticket, sha

    def window(self, keep_tests: bool = True, sha: str | None = None):
        """The project with the change's files at sha (default base_sha); tests kept unless asked."""
        at = sha or self.sha
        paths = fair_base.plan(self.ctx.project, at, keep_tests)
        return fair_base.reverted(self.ctx, self.ticket, at, paths)

    def run(self, command: str, timeout: int, keep_tests: bool = True, sha: str | None = None) -> dict:
        with self.window(keep_tests, sha):
            return run_shell(command, self.ctx.project, timeout, env=fair_base.base_env(self.ctx))

    def has_go(self, package: str, sha: str | None = None) -> bool:
        """Whether the package holds .go files at sha, read from git."""
        prefix = package.removeprefix("./").strip("/")
        out = _git(self.ctx.project, "ls-tree", "--name-only", sha or self.sha, "--", f"{prefix}/" if prefix else ".")
        return any(line.endswith(".go") for line in out.splitlines())


def _state_rel(ctx: Context, path: Path) -> str:
    """A ticket file's path as the checkout sees it: .factory/tickets/... (a lane gets a mirror, lanes.py)."""
    return path.relative_to(ctx.state.parent).as_posix()


def _example_command(ctx: Context, path: Path) -> str | None:
    """The command named on the first `run:` comment line, or a direct run of a script."""
    lines = example_files.lines(path, tickets.NO_REJECT)
    if lines is None:
        return None
    if example_files.has_run_line(lines):
        return example_files.directive(lines[0], "run")
    if path.suffix == ".md":
        return None
    rel = _state_rel(ctx, path)
    if path.suffix == ".sh" or os.access(path, os.X_OK):
        return f"sh {rel}"
    if path.suffix == ".py":
        return f"python3 {rel}"
    return None


def example_command(ctx: Context, path: Path) -> str | None:
    return _example_command(ctx, path)


_item = item


def run_example(path: Path, command: str, tree: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """One frozen example on one tree, placed at its `at:` path when it names one."""
    place = example_files.place(path, tickets.NO_REJECT)
    if place is None:
        return run_shell(command, tree, timeout, env)
    problem = example_files.bad_place(place, (tree,))
    if problem is not None:
        return {"result": "error", "detail": problem, "code": None}
    with example_files.placed(tree, place, path.read_bytes()):
        return run_shell(command, tree, timeout, env)


def keeps_behaviour(ctx: Context, ticket: str) -> bool:
    """Whether the ticket is a refactoring: its examples hold before and after, and no test can fail without it."""
    try:
        return tickets.meta(ctx, ticket)["kind"] == "refactor"
    except FactoryError:
        return False


def _judge_pair(check: str, command: str, base: dict, head: dict, before: str, keeps: bool = False) -> dict:
    """Fail when the base side passes or the change side does not. Do not edit the example. In a refactoring (keeps) an
    example that passes on both sides is what it should be, and earns no pass (proof.py)."""
    if base["result"] == "error" or head["result"] == "error":
        detail = f"{before} {base['detail']}; change {head['detail']}"
        return _item(check, command, "error", detail)
    if keeps and base["code"] == head["code"] == 0:
        return _item(check, command, "skipped", "passes before and after, as a refactoring keeps it")
    if base["code"] == 0 and not keeps:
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


def _frozen_examples(ctx: Context, base: _Base, timeout: int) -> list[dict]:
    ticket = base.ticket
    folder = tickets.ticket_dir(ctx, ticket) / tickets.EXAMPLES
    if not folder.is_dir():
        return []
    files = [
        path for path in sorted(folder.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    ]
    runnable = [(path, _example_command(ctx, path)) for path in files]
    evidence = [
        _item(_state_rel(ctx, path), "", "fail", _UNRUNNABLE)
        for path, command in runnable if command is None and _is_example(path)
    ]
    if not any(command for _path, command in runnable):
        return evidence
    gone, keeps = retire.retired(ctx, ticket), keeps_behaviour(ctx, ticket)
    for path, command in runnable:
        rel = _state_rel(ctx, path)
        if path.relative_to(folder.parent).as_posix() in gone:
            evidence.append(_item(rel, "", "skipped", gone[path.relative_to(folder.parent).as_posix()]))
            continue
        if command is None:
            if not _is_example(path):
                evidence.append(_item(rel, "", "skipped", "no runnable command"))
            continue
        place = example_files.place(path, tickets.NO_REJECT)
        problem = place and example_files.bad_place(place, (ctx.project,))
        if problem:
            evidence.append(_item(rel, command, "error", problem))
            continue
        with base.window():
            before = run_example(path, command, ctx.project, timeout, fair_base.base_env(ctx))
        after = run_example(path, command, ctx.project, timeout)
        evidence.append(_judge_pair(rel, command, before, after, "base", keeps))
    return evidence

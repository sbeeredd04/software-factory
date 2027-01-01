"""The base side and frozen examples for `factory verify` (split from verify_run.py)."""

from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

from factory_cli import (
    config, example_files, fair_base, retire, tally, tickets,
)
from factory_cli.verify_shell import item, run_check, run_shell
from factory_cli.common import Context, FactoryError

# Frozen examples are small scripts. A minute is enough; a hang is environment,
# not a backgrounded command. Project checks use checks.timeout_seconds (default 15 min).
EXAMPLE_TIMEOUT = 60


def _timeout(ctx: Context, override: int | None, checks: dict | None = None) -> int:
    if override is not None:
        if override <= 0:
            raise FactoryError("invalid_timeout", "--timeout must be a positive number of seconds")
        return override
    if checks is None:
        checks = config.load(ctx).get("checks", {})
    raw = checks.get("timeout_seconds", 900)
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
        """The project with the change's files at sha (default: where the change starts); tests kept unless asked."""
        at = sha or self.sha
        paths = fair_base.plan(self.ctx.project, at, keep_tests)
        return fair_base.reverted(self.ctx, self.ticket, at, paths)

    def run(self, command: str, timeout: int, keep_tests: bool = True, sha: str | None = None, check: bool = False) -> dict:
        """One command in the window; check says that it is a recorded test or lint command (verify_shell.strict)."""
        with self.window(keep_tests, sha):
            return (run_check if check else run_shell)(command, self.ctx.project, timeout, env=fair_base.base_env(self.ctx))

    def has_go(self, package: str, sha: str | None = None) -> bool:
        """Whether the package holds .go files at sha, read from git."""
        prefix = package.removeprefix("./").strip("/")
        out = _git(self.ctx.project, "ls-tree", "--name-only", sha or self.sha, "--", f"{prefix}/" if prefix else ".")
        return any(line.endswith(".go") for line in out.splitlines())


def state_rel(ctx: Context, path: Path) -> str:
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
    rel = shlex.quote(state_rel(ctx, path))
    if path.suffix == ".py":
        return f"python3 {rel}"
    if path.suffix == ".sh" or os.access(path, os.X_OK):
        return f"sh {rel}"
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
    return tickets.judged_as(ctx, ticket) == "refactor"


def _both_green(check: str, command: str, base: dict, head: dict, detail: str) -> dict:
    """Two zero exits may support unchanged behaviour but cannot prove a new one."""
    for side, run in (("base", base), ("change", head)):
        if reason := tally.empty_reason(run):
            return _item(check, command, "skipped", f"{side}: {reason}")
    return {**_item(check, command, "skipped", detail), "passed_both": True}


def _judge_pair(check: str, command: str, base: dict, head: dict, before: str, keeps: bool = False) -> dict:
    """Fail when the base side passes or the change side does not, or when no test passed on the change that did not
    before (tally.unearned). Do not edit the example. In a refactoring (keeps) an example that passes on both sides is
    what it should be, and earns no pass (proof.py)."""
    if base["result"] == "error" or head["result"] == "error":
        detail = f"{before} {base['detail']}; change {head['detail']}"
        return _item(check, command, "error", detail)
    if keeps and base["code"] == head["code"] == 0:
        return _both_green(check, command, base, head, "passes before and after, as a refactoring keeps it")
    if base["code"] == 0 and not keeps:
        return _item(
            check, command, "fail",
            f"passes on the base; does not discriminate (base exit 0, change exit {head['code']})",
        )
    if head["code"] != 0:
        return _item(
            check, command, "fail",
            f"fails on the change (base exit {base['code']}, change exit {head['code']}): {head['detail']}",
        )
    unearned = tally.unearned(base, head)
    if unearned:
        return _item(check, command, "fail", f"{unearned}; does not discriminate (base exit {base['code']}, change exit 0)")
    return _item(check, command, "pass", f"base exit {base['code']}; change exit 0")


_UNRUNNABLE = (
    "frozen example verify cannot run: its first line is not '# run:', '// run:' or '-- run:'"
    " and it is not .py, .sh or executable. Examples cannot change after freeze, so park and"
    " ask for a new intent entry and intake"
)


def _judge_spike(check: str, command: str, red: str, head: dict) -> dict:
    """A spike is done when its decision is recorded, and the record is in .factory/, which no base side puts back. So
    both sides would read the same log. The example failed in freeze's trial run and passes now: that is the proof."""
    if head["result"] == "error":
        return _item(check, command, "error", f"change {head['detail']}")
    if head["code"] != 0:
        return _item(check, command, "fail", f"fails on the change (at freeze {red}; change exit {head['code']}): {head['detail']}")
    if reason := tally.empty_reason(head):
        return _item(check, command, "fail", f"at freeze {red}; no test passed on the change ({reason})")
    return _item(check, command, "pass", f"at freeze {red}; change exit 0")


def _record_skips(judged: dict, run: dict, key: str) -> None:
    """Count omissions only beside observed passes on this side of the frozen command."""
    counts = tally.of(run)
    if counts and counts.passed and counts.skipped:
        judged[key] = counts.skipped


def _frozen_examples(ctx: Context, base: _Base, timeout: int) -> list[dict]:
    """One item for each example of the ticket. A helper file beside them is not run on its own."""
    ticket, evidence = base.ticket, []
    folder = tickets.ticket_dir(ctx, ticket)
    gone, keeps = retire.retired(ctx, ticket), keeps_behaviour(ctx, ticket)
    red = tickets.red_at_freeze(ctx, ticket) if tickets.judged_as(ctx, ticket) == "spike" else {}
    for path in tickets.cases(ctx, ticket):
        rel, name, command = state_rel(ctx, path), path.relative_to(folder).as_posix(), _example_command(ctx, path)
        if name in gone:
            evidence.append(_item(rel, "", "skipped", gone[name]))
            continue
        if command is None:
            evidence.append(_item(rel, "", "fail", _UNRUNNABLE))
            continue
        place = example_files.place(path, tickets.NO_REJECT)
        problem = place and example_files.bad_place(place, (ctx.project,))
        if problem:
            evidence.append(_item(rel, command, "error", problem))
            continue
        if name in red:
            after = run_example(path, command, ctx.project, timeout)
            judged = _judge_spike(rel, command, red[name], after)
        else:
            with base.window():
                before = run_example(path, command, ctx.project, timeout, fair_base.base_env(ctx))
            after = run_example(path, command, ctx.project, timeout)
            judged = _judge_pair(rel, command, before, after, "base", keeps)
            if judged.get("passed_both"):
                _record_skips(judged, before, "base_skipped")
        if judged["result"] == "pass" or judged.get("passed_both"):
            _record_skips(judged, after, "skipped")
        evidence.append(judged)
    return evidence

"""The whole test suite at every verify and at a local landing, when it is quick.

Verify aims pytest and go test at the tests that a name or an import ties to the change (verify_scope.py), since in large
projects the whole suite took 47% of an agent's time. Then nobody checks the rest: a test that drives the command line names no
module. Agents ran the suite by hand instead, in 23 of 24 measured runs, and told the director so (H58): that costs the same and is bound to
no patch. So the suite runs last, once nothing else stands in the way, for at most checks.suite_seconds (0 leaves it out). One that
takes longer is stopped, said not to have run, and left alone for a day. A red run gets a second try, since a test that fails now and
then is no fault of the change; red twice is compared with the base like any project check.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

from factory_cli import config, tally, verify_scope, verify_shell
from factory_cli.common import Context, FactoryError, now, parse_time, read_json, write_json

CHECK = "suite"
LATE = "does not end within"
NO_TESTS = 5  # pytest's exit code when it collects none
REST = timedelta(days=1)


def _seconds(ctx: Context, checks: dict | None = None) -> int:
    if checks is None:
        checks = config.load(ctx).get("checks", {})
    value = checks.get("suite_seconds", 60) if isinstance(checks, dict) else 60
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise FactoryError("corrupt_config", "checks.suite_seconds must be a whole number of seconds; 0 leaves the suite out")
    return value


def _late_file(ctx: Context) -> Path:
    return ctx.state / "cache" / "slow-suite.json"


def _late(ctx: Context) -> dict[str, dict]:
    """The commands that did not end in time during the last day, as {command: {seconds, at}}."""
    path = _late_file(ctx)
    try:
        found = read_json(path) if path.is_file() else {}
    except FactoryError:
        return {}
    recent = parse_time(now()) - REST
    return {command: entry for command, entry in found.items()
            if isinstance(entry, dict) and "at" in entry and parse_time(entry["at"]) > recent}


def allowed(ctx: Context, command: str) -> int:
    """The seconds a whole run of this test command may take here: checks.suite_seconds, and 0 when it did not end within
    that during the last day."""
    limit = _seconds(ctx)
    return 0 if _late(ctx).get(command, {}).get("seconds", 0) >= limit else limit


def evidence(ctx: Context, ran: dict[str, dict], judge: Callable[[str], dict],
             checks: dict | None = None) -> list[dict]:
    """One item for each test command that has not run whole yet; ran keeps its run, which judge reads."""
    limit, late, found = _seconds(ctx, checks), _late(ctx), []
    for command in verify_scope.commands(ctx, "test", checks) if limit else []:
        if command in ran:
            continue
        strict = verify_shell.strict(command)
        eligible = late.get(command, {}).get("seconds", 0) < limit
        outcome = verify_shell.run_once(strict, ctx.project, limit) if eligible else None
        if outcome is None or outcome["result"] == "error":
            if outcome is not None:
                write_json(_late_file(ctx), {**late, command: {"seconds": limit, "at": now()}})
            found.append(verify_shell.item(CHECK, command, "skipped", f"{LATE} {limit} s, so only the tests related to the change ran"))
            continue
        retry = verify_shell.run_once(strict, ctx.project, limit) if outcome["code"] else None
        empty = tally.empty_reason(retry) if retry and retry["code"] == 0 else None
        if retry and retry["code"] == 0 and not empty:
            found.append(verify_shell.item(CHECK, command, "pass", f"passes when run again; the first run: {outcome['detail']}"))
        elif outcome["code"] == NO_TESTS and "pytest" in command:
            found.append(verify_shell.item(CHECK, command, "skipped", "the project has no test"))
        else:
            ran[command] = outcome
            item = {**judge(command), "check": CHECK}
            if empty:
                item["detail"] += f"; retry: {empty}"
            found.append(item)
    return found

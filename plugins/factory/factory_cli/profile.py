"""`factory profile`: prove candidate check commands and keep the verification recipe current.

`profile prove` runs each command in a scratch worktree of HEAD (`git worktree add --detach`), so the
checkout, its index and its worktree list are left as they were, and writes
`.factory/profile/recipe.toml` with each command's result and the sha256 of the files it reads.

Prove rule: a test command is proven when it exits 0, or exits nonzero after running at least one
test (the base is red). It is broken on exit 126 or 127, zero tests counted, or a collection or
missing-script error. Output the parser cannot count is "uncounted": proven on exit 0, unproven
otherwise. A lint command is proven unless it exits 126 or 127.

`ensure_fresh` is the lazy re-prove that begin and verify call: a recipe whose inputs changed, or
that is marked broken, is proved once more with its recorded commands. It never refuses or parks.
`backstop` marks the recipe broken when verify's own test run counts zero tests or exits 126/127.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from factory_cli import config, facts, failing_units, override_checks, planted
from factory_cli.common import Context, FactoryError, atomic_write, now, shown
from factory_cli.verify_shell import clip, run_shell

RECIPE = "profile/recipe.toml"
PROFILE_DIR = "profile"
LOG_DIR = "profile/logs"
DEFAULT_TIMEOUT = 300
DEP_DIRS = ("node_modules", ".venv", "venv")
_COLLECT = re.compile(
    r"ERROR collecting|errors? during collection|ImportError while importing|Missing script|"
    + facts.NPM_DEFAULT_TEST + r"|No tests found|no test files", re.I)


def recipe_path(ctx: Context) -> Path:
    return ctx.state / RECIPE


def _sum(pattern: str, text: str) -> int:
    return sum(int(n) for n in re.findall(pattern, text))


def count_tests(runner: str, output: str, code: int | None) -> int | None:
    """Tests the run reports, or None when this runner's output cannot be counted."""
    if runner == "pytest":
        if code == 5 or "no tests ran" in output:
            return 0
        tallies = re.findall(r"^=*\s*(\d+ [a-z].*?) in \d+(?:\.\d+)?s", output, re.M)
        if not tallies:
            return None
        return _sum(r"(\d+) (?:passed|failed|skipped|xfailed|xpassed)", tallies[-1])
    if runner == "unittest":
        found = re.findall(r"^Ran (\d+) tests?", output, re.M)
        return int(found[-1]) if found else None
    if runner == "node-test":
        found = re.findall(r"^(?:#|\S) tests (\d+)", output, re.M)
        return int(found[-1]) if found else None
    if runner == "jest":
        found = re.findall(r"^Tests:.*?(\d+) total", output, re.M)
        return int(found[-1]) if found else (0 if "No tests found" in output else None)
    if runner == "vitest":
        found = re.findall(r"Tests\s+.*\((\d+)\)", output)
        return int(found[-1]) if found else None
    if runner == "mocha":
        return _sum(r"(?m)^\s*(\d+) (?:passing|failing|pending)", output) if re.search(r"\d+ passing", output) else None
    if runner == "go":
        packages = re.findall(r"^(ok  |FAIL|\?   )\t", output, re.M)
        if packages and all(p.startswith("?") for p in packages):
            return 0
        return sum(1 for p in packages if not p.startswith("?")) or None
    if runner == "cargo":
        found = re.findall(r"test result: \w+\. (\d+) passed; (\d+) failed", output)
        return sum(int(a) + int(b) for a, b in found) if found else None
    return None


def judge(kind: str, runner: str, outcome: dict) -> dict:
    """Status of one command run under the prove rule."""
    code = outcome.get("code")
    output = outcome.get("output", "") or outcome.get("detail", "")
    counted = count_tests(runner, output, code) if kind == "test" else None
    result = {"exit": code, "tests_counted": counted, "red": bool(code), "note": ""}
    if outcome.get("result") == "error":
        return {**result, "status": "unproven", "note": outcome.get("detail", "did not finish")}
    if code in (126, 127):
        return {**result, "status": "broken", "note": f"exit {code}: the command was not found or not executable"}
    if kind == "lint":
        return {**result, "status": "proven"}
    if counted == 0:
        return {**result, "status": "broken", "note": "zero tests counted"}
    if code and _COLLECT.search(output) and not counted:
        return {**result, "status": "broken", "note": "collection or missing-script error before any test"}
    if code == 0:
        return {**result, "status": "proven", "note": "" if counted is not None else "uncounted: exit 0, tests not counted"}
    if counted:
        failing = failing_units.failing(runner, output) if runner in ("pytest", "go") else None
        return {**result, "status": "proven", "note": "base is red", "failing": failing or []}
    return {**result, "status": "unproven", "note": "uncounted: nonzero exit and no test count"}


def _git(project: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail.strip()}") from exc


class Scratch:
    """A detached worktree of HEAD outside the project, removed and pruned on exit."""

    def __init__(self, project: Path) -> None:
        self.project = project
        self.holder = Path(tempfile.mkdtemp(prefix="factory-prove-"))
        self.tree = self.holder / "tree"

    def __enter__(self) -> Path:
        try:
            _git(self.project, "rev-parse", "--verify", "HEAD")
            _git(self.project, "worktree", "add", "--detach", "--quiet", str(self.tree), "HEAD")
        except FactoryError as exc:
            shutil.rmtree(self.holder, ignore_errors=True)
            raise FactoryError("no_commit", f"cannot open a scratch worktree of HEAD; commit first ({exc.message})") from exc
        for name in DEP_DIRS:  # ignored dependency folders the scratch tree would lack
            source = self.project / name
            if source.is_dir() and not (self.tree / name).exists():
                (self.tree / name).symlink_to(source, target_is_directory=True)
        return self.tree

    def __exit__(self, *exc: object) -> None:
        removed = subprocess.run(["git", "-C", str(self.project), "worktree", "remove", "--force", str(self.tree)],
                                 capture_output=True, check=False)
        shutil.rmtree(self.holder, ignore_errors=True)
        if removed.returncode != 0:  # only then is our entry left behind; prune drops it
            subprocess.run(["git", "-C", str(self.project), "worktree", "prune"], capture_output=True, check=False)


def _timeout(ctx: Context, override: int | None) -> int:
    if override is not None:
        if override <= 0:
            raise FactoryError("invalid_timeout", "--timeout must be a positive number of seconds")
        return override
    try:
        value = int(config.load(ctx).get("profile", {}).get("timeout_seconds", DEFAULT_TIMEOUT))
    except (FactoryError, TypeError, ValueError):
        return DEFAULT_TIMEOUT
    return value if value > 0 else DEFAULT_TIMEOUT


def prove(ctx: Context, planned: list[dict], timeout: int | None = None, plant: bool = True,
          patch: str | None = None) -> dict:
    """Run each planned {kind, command, source?} in one scratch worktree; write and return the recipe.

    plant: also try planted breaks (planted.py); without it, a command keeps its earlier break record.
    """
    if not planned:
        raise FactoryError("no_candidates", "no test or lint command was given or found; pass --test or --lint")
    configured = _configured_checks(ctx)
    for item in planned:
        override_checks.check_command(item["command"])
        if not facts.recognised(item["command"]) and item["command"] not in configured:
            raise FactoryError(
                "unrecognised_command",
                f"{item['command']!r} is not a recognised test or lint runner call and not a recorded check; "
                "record it with factory config set-checks first, or give the runner call itself",
            )
    limit = _timeout(ctx, timeout)
    files = facts.git_files(ctx.project)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    logs = ctx.state / LOG_DIR
    _ignore_profile(ctx)
    commands = []
    earlier = {c.get("command"): c.get("break") for c in ((load(ctx) or {}).get("commands") or [])}
    with Scratch(ctx.project) as tree:
        head = _git(ctx.project, "rev-parse", "HEAD").strip()
        for index, item in enumerate(planned, 1):
            runner = facts.runner_of(item["command"], ctx.project)
            started = time.monotonic()
            outcome = run_shell(item["command"], tree, limit, env)
            seconds = round(time.monotonic() - started, 2)
            log = logs / f"{item['kind']}-{index}.log"
            atomic_write(log, outcome.get("output") or outcome.get("detail") or "")
            judged = judge(item["kind"], runner, outcome)
            commands.append({
                "break": _kept(_break(tree, files, item, runner, outcome, judged, limit, env, patch), earlier.get(item["command"]))
                if plant else earlier.get(item["command"]),
                "kind": item["kind"], "command": item["command"], "runner": runner,
                "source": item.get("source") or "given", "seconds": seconds, "log": shown(ctx, log),
                "detail": clip(outcome.get("detail", "")),
                "inputs": facts.hashes(ctx.project, _inputs(ctx, item, files), committed=True),
                **judged,
            })
    recipe = {"schema": 1, "status": overall(commands), "proven_at": head, "proven_on": now(), "commands": commands}
    write_recipe(ctx, recipe)
    return recipe


def _break(tree: Path, files: list[str], item: dict, runner: str, outcome: dict, judged: dict, limit: int,
           env: dict[str, str], patch: str | None) -> dict:
    """Seen failing on a planted break, tried only once the untouched run is proven."""
    if judged["status"] != "proven":
        return {"seen_failing": False, "how": "none", "tried": 0, "result": "not run",
                "detail": "the untouched run is not proven"}
    return planted.seen_failing(tree, files, item["kind"], runner, item["command"], outcome, limit, env,
                                lambda run: count_tests(runner, run.get("output", ""), run.get("code")), patch)


def _kept(found: dict, before: dict | None) -> dict:
    """A break that did not fail this command keeps an earlier proof (a lint-only patch, say)."""
    return before if not found.get("seen_failing") and isinstance(before, dict) and before.get("seen_failing") else found


def _configured_checks(ctx: Context) -> set[str]:
    try:
        checks = config.load(ctx).get("checks", {})
    except FactoryError:
        return set()
    return {c for key in ("test", "lint") for c in checks.get(key, []) if isinstance(c, str)}


def _inputs(ctx: Context, item: dict, files: list[str]) -> list[str]:
    """The runner's config files, plus the file the candidate was found in."""
    names = facts.inputs_for(ctx.project, item["command"], files)
    source = str(item.get("source") or "").rpartition(":")[0]
    if source and source in files:
        names.append(source)
    return names


def _ignore_profile(ctx: Context) -> None:
    """The recipe and its logs are local evidence, not tracked (pending director sign-off)."""
    marker = ctx.state / PROFILE_DIR / ".gitignore"
    if not marker.is_file():
        atomic_write(marker, "*\n")


def overall(commands: list[dict]) -> str:
    statuses = [c["status"] for c in commands]
    if "broken" in statuses:
        return "broken"
    if any(c["kind"] == "test" and c["status"] == "proven" for c in commands):
        return "proven"
    return "unproven" if commands else "missing"


def _toml(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, list):
        if value and isinstance(value[0], dict):
            inner = ",\n".join(f"  {_toml(item)}" for item in value)
            return f"[\n{inner},\n]"
        return "[" + ", ".join(_toml(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{key} = {_toml(val)}" for key, val in sorted(value.items()) if val is not None) + " }"
    return json.dumps(str(value))


def render(recipe: dict) -> str:
    lines = ["# Verification recipe, written by `factory profile prove`. Kernel-owned: do not edit.",
             "# Re-proved when an input's sha256 changes (factory begin, factory verify)."]
    for key in ("schema", "status", "proven_at", "proven_on", "note"):
        if recipe.get(key) is not None:
            lines.append(f"{key} = {_toml(recipe[key])}")
    for command in recipe.get("commands", []):
        lines += ["", "[[commands]]"]
        for key, val in sorted(command.items()):
            if val is not None:
                lines.append(f"{key} = {_toml(val)}")
    return "\n".join(lines) + "\n"


def write_recipe(ctx: Context, recipe: dict) -> None:
    atomic_write(recipe_path(ctx), render(recipe))


def load(ctx: Context) -> dict | None:
    path = recipe_path(ctx)
    if not path.is_file():
        return None
    doc = facts.read_toml(path)
    if doc is None:
        return {"schema": 1, "status": "broken", "commands": [], "note": "recipe.toml does not parse"}
    return doc


def summary(ctx: Context) -> dict:
    """{status, stale, changed[], proven_at, commands[]}; status missing without a recipe."""
    recipe = load(ctx)
    if recipe is None:
        return {"status": "missing", "stale": False, "changed": [], "commands": []}
    changed = sorted({p for c in recipe.get("commands", [])
                      for p in facts.changed(ctx.project, c.get("inputs", []), committed=True)})
    return {
        "status": recipe.get("status", "broken"), "stale": bool(changed), "changed": changed,
        "proven_at": recipe.get("proven_at"), "note": recipe.get("note", ""),
        "commands": [{k: c.get(k) for k in ("kind", "command", "status", "tests_counted", "seconds", "note", "break")}
                     for c in recipe.get("commands", [])],
    }


def ensure_fresh(ctx: Context) -> dict | None:
    """Lazy re-prove for begin and verify: None without a recipe; never raises."""
    try:
        state = summary(ctx)
        if state["status"] == "missing":
            return None
        if not state["stale"]:  # a broken recipe waits for a changed input or a new prove
            return {"status": state["status"], "reproved": False, "changed": []}
        planned = [{"kind": c["kind"], "command": c["command"], "source": c.get("source")}
                   for c in (load(ctx) or {}).get("commands", []) if c.get("command")]
        fresh = prove(ctx, planned, plant=False)  # one run per command; break records carried
        return {"status": fresh["status"], "reproved": True, "changed": state["changed"]}
    except (FactoryError, OSError, KeyError, TypeError, ValueError) as exc:
        return {"status": "error", "reproved": False, "changed": [], "note": str(exc)}


def backstop(ctx: Context, outcomes: dict[str, dict]) -> dict | None:
    """Mark the recipe broken when a verify test run exited 126/127 or counted zero tests."""
    try:
        recipe = load(ctx)
        if recipe is None:
            return None
        reasons = []
        recorded = {c.get("command") for c in recipe.get("commands", []) if c.get("kind") == "test"}
        for command, outcome in outcomes.items():
            if command not in recorded or outcome.get("result") == "error" or outcome.get("code") is None:
                continue  # a narrowed run may select zero tests on purpose; a timeout proves nothing
            runner = facts.runner_of(command, ctx.project)
            if outcome.get("code") in (126, 127):
                reasons.append(f"{command}: exit {outcome['code']}")
            elif count_tests(runner, outcome.get("output", ""), outcome.get("code")) == 0:
                reasons.append(f"{command}: zero tests counted")
        if not reasons:
            return {"status": recipe.get("status"), "broken_by": []}
        recipe["status"] = "broken"
        recipe["note"] = "verify backstop: " + "; ".join(reasons)
        write_recipe(ctx, recipe)
        return {"status": "broken", "broken_by": reasons}
    except (FactoryError, OSError, KeyError, TypeError, ValueError) as exc:
        return {"status": "error", "broken_by": [], "note": str(exc)}


def _planned(args: argparse.Namespace, ctx: Context) -> list[dict]:
    given = [{"kind": "test", "command": c} for c in args.test or []]
    given += [{"kind": "lint", "command": c} for c in args.lint or []]
    if given:
        return given
    return [{"kind": c["kind"], "command": c["command"], "source": c["source"]} for c in facts.candidates(ctx.project)]


def _prove(args: argparse.Namespace, ctx: Context) -> dict:
    patch = None
    if args.break_patch:
        try:
            patch = Path(args.break_patch).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise FactoryError("invalid_break", f"cannot read break patch {args.break_patch}: {exc}") from exc
    recipe = prove(ctx, _planned(args, ctx), args.timeout, patch=patch)
    return {"path": shown(ctx, recipe_path(ctx)), "recipe": recipe}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `profile prove` and `profile show`."""
    parser = sub.add_parser("profile", help="prove check commands and show the verification recipe")
    profile_sub = parser.add_subparsers(dest="profile_command", required=True)
    prove_cmd = profile_sub.add_parser("prove", help="run candidate commands in a scratch worktree; write the recipe")
    prove_cmd.add_argument("--test", action="append", metavar="CMD", help="a test command to prove; repeat for more")
    prove_cmd.add_argument("--lint", action="append", metavar="CMD", help="a lint command to prove; repeat for more")
    prove_cmd.add_argument("--timeout", type=int, metavar="N", help="seconds per command; default profile.timeout_seconds")
    prove_cmd.add_argument("--break", dest="break_patch", metavar="PATCH",
                           help="a patch that must make each command fail; default: planted mutants for tests")
    prove_cmd.set_defaults(func=_prove)
    show = profile_sub.add_parser("show", help="the recipe's status and whether its inputs changed")
    show.set_defaults(func=lambda args, ctx: summary(ctx))

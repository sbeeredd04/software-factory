"""`factory preflight`: fail-closed probes before unattended work, and the base smoke check (DE14, DE15).

Probes (config autopilot.probes): git (an author identity), remote (`git ls-remote` of the remote
that finished work goes to answers), disk (free space above autopilot.min_free_gb), project (doctor is healthy), and the
opt-in gh (`gh auth status`) and docker (`docker info`). The smoke check runs every
checks.test command on the base (the tip of the branch finished work goes into, unmerged.into, else HEAD): in the checkout when
that stands clean at this commit, else in a scratch worktree, which lacks what git ignores. A command that could not start or
did not end tells nothing about the base: the status is untested, not fail, and says what helps; it does not pass either. A
pass is kept per base sha in .factory/cache/smoke.json; anything else is run again, since its cause may lie outside the commit.
No test command means the smoke is skipped, and says so.

Unattended, `factory queue claim` and `factory begin` refuse until the latest preflight passed
within autopilot.preflight_max_age_minutes (capped at MAX_AGE_MINUTES): an older pass re-runs
every probe first. A moved base is smoked again. run() records a failing result before it probes,
so a crash leaves no older pass behind; an empty probe list fails. Both cache files are kernel
state (protect.py), so the agent cannot write a pass. A base that is red or untested refuses with a five-line ask. Not built yet: the
self-repair list, connector sign-in probes and the end-to-end dry run as an enablement gate.
"""

from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from factory_cli import ask, config, fair_base, leftovers, project, prove_tree, setup, setup_commit, unmerged
from factory_cli.common import Context, FactoryError, now, parse_time, read_json, run_git, write_json
from factory_cli.verify_shell import run_shell

SCHEMA = 1
PROBE_TIMEOUT = 30
MAX_AGE_MINUTES = 240
_NOT_THERE = re.compile(r"no such file|not found|cannot find|no module named|ENOENT", re.IGNORECASE)


def _run(argv: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, errors="replace",
                              timeout=PROBE_TIMEOUT, check=False)
    except FileNotFoundError:
        return False, f"{argv[0]} is not installed"
    except subprocess.TimeoutExpired:
        return False, f"{' '.join(argv[:3])} timed out after {PROBE_TIMEOUT}s"
    text = " ".join((proc.stderr or proc.stdout).split())[:200]
    return proc.returncode == 0, text or f"exit {proc.returncode}"


def _cfg(ctx: Context) -> dict:
    raw = config.load(ctx).get("autopilot")
    return raw if isinstance(raw, dict) else {}


def _probe(ctx: Context, name: str) -> dict:
    where = ctx.project
    if name == "git":
        ok, detail = _run(["git", "var", "GIT_AUTHOR_IDENT"], where)
    elif name == "remote":
        there = setup_commit.remote(ctx) or "origin"
        ok, detail = _run(["git", "ls-remote", "--heads", there], where)
        detail = f"{there} answers" if ok else f"{there} does not answer: {detail}"
    elif name == "disk":
        need = float(_cfg(ctx).get("min_free_gb", 2))
        free = shutil.disk_usage(where).free / 1024 ** 3
        ok, detail = free >= need, f"{free:.1f} GB free, need {need:g}"
    elif name == "project":
        report = setup.diagnose(ctx)
        ok = bool(report["healthy"])
        detail = "healthy" if ok else ", ".join(sorted({f["code"] for f in report["faults"]}))
    elif name == "gh":
        ok, detail = _run(["gh", "auth", "status"], where)
    elif name == "docker":
        ok, detail = _run(["docker", "info", "--format", "{{.ServerVersion}}"], where)
    else:
        ok, detail = False, f"unknown probe {name!r}"
    return {"name": name, "ok": ok, "detail": detail}


def base_sha(ctx: Context) -> str:
    """The tip of the branch finished work goes into; HEAD, which may be a run's own branch, only while there is none."""
    tip = unmerged.into(ctx)[1]
    if tip:
        return tip
    ok, out = _run(["git", "rev-parse", "--verify", "-q", "HEAD"], ctx.project)
    if ok:
        return out
    raise FactoryError("no_commit", "no base commit: the repository has no HEAD")


def _smoke_cache(ctx: Context) -> Path:
    return ctx.state / "cache" / "smoke.json"


def _lacking(ctx: Context, tree: Path) -> list[str]:
    """What git ignores in the main checkout and tree has not, be it a scratch worktree or a lane; caches and state are no
    loss."""
    main = ctx.home or ctx.project
    listed = run_git(main, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z").split("\0")
    return [name for name in listed if name and not name.startswith((".factory/", ".claude/")) and "cache" not in name.rstrip("/").rpartition("/")[2]
            and not name.endswith((".pyc", ".DS_Store")) and not (tree / name).exists()]


def _untested(ctx: Context, outcome: dict, sha: str, lacking: list[str]) -> str | None:
    """What helps a command that could not start, or did not end; None when it did its work."""
    if outcome["result"] == "error":
        return f"did not end ({outcome['detail']}): factory preflight --timeout SECONDS gives it longer"
    if lacking and (outcome["code"] in (126, 127) or _NOT_THERE.search(outcome.get("output", ""))):
        there = f"cd {shlex.quote(str(ctx.home))}, " if ctx.lane else ""
        return (f"ran in a worktree that lacks what git ignores in the main checkout ({', '.join(lacking[:3])}). It runs in that one "
                f"when it is clean at the base: {there}commit what is open, git switch --detach {sha[:12]}, then factory preflight again")
    if outcome["code"] in (126, 127):
        return "is not there or cannot be run: install what it needs, or name another with factory config set-checks --test"
    return None


def _run_on(ctx: Context, sha: str, commands: list[str], limit: int) -> dict:
    """{status, commands[], ran_in, help?} of the commands on sha."""
    ran, helps, red = [], [], False
    with leftovers.quietly(ctx), prove_tree.tree_of(ctx, sha) as (tree, where):  # a test that writes in the checkout leaves it as it was
        lacking = _lacking(ctx, tree)
        env = fair_base.base_env(ctx) if where == "checkout" else None
        for command in commands:
            outcome = run_shell(command, tree, limit, env)
            ran.append({"command": command, "result": outcome["result"], "detail": outcome["detail"]})
            why = _untested(ctx, outcome, sha, lacking) if outcome["result"] != "pass" else None
            red = red or (outcome["result"] != "pass" and why is None)
            helps += [f"`{command}` {why}"] if why else []
    status = "fail" if red else "untested" if helps else "pass"
    return {"status": status, "commands": ran, "ran_in": where, **({"help": "; ".join(helps)} if status == "untested" else {})}


def smoke(ctx: Context, sha: str, timeout: int | None = None) -> dict:
    """Run checks.test on sha, until it passed once."""
    path = _smoke_cache(ctx)
    cache = read_json(path) if path.is_file() else {"schema": SCHEMA, "results": {}}
    cfg = config.load(ctx)
    commands = [str(c) for c in cfg["checks"].get("test") or []]
    known = cache["results"].get(sha) or {}
    if known.get("status") == "pass" and [ran["command"] for ran in known["commands"]] == commands:
        return {**known, "cached": True}
    result: dict = {"sha": sha, "at": now()}
    if not commands:
        return {**result, "commands": [], "status": "skipped", "cached": False,
                "note": "no checks.test command is configured, so the base was not checked"}
    result.update(_run_on(ctx, sha, commands, int(timeout or cfg["checks"].get("timeout_seconds", 900))))
    if result["status"] == "pass":
        cache["results"][sha] = result
        write_json(path, cache)
    return {**result, "cached": False}


def _ask(sha: str, checked: dict) -> str:
    if checked["status"] == "untested":
        return ask.render(f"test the base {sha[:12]}, which was not: {checked['help']}", "none",
                          "nothing says whether the base is red or green; nothing was changed",
                          "unattended work stays off until the base was tested", f"test base {sha[:12]} that way?")
    return ask.render(f"fix the red base {sha[:12]}, the tip of the branch finished work goes into, or name a fix ticket",
                      "none", "building on a red base hides new breaks; nothing was changed",
                      "unattended work stays off until the base is green", f"file a fix ticket for base {sha[:12]}?")


def _stops(checked: dict) -> bool:
    return checked["status"] not in ("pass", "skipped")


def run(ctx: Context, timeout: int | None = None) -> dict:
    """Every configured probe, then the smoke on the base. Records the result; ok only when all pass."""
    if not project.installed_path(ctx).is_file():
        setup.require_healthy(ctx)
    path = ctx.state / "cache" / "preflight.json"
    write_json(path, {"schema": SCHEMA, "at": now(), "ok": False, "probes": [], "note": "preflight started and did not finish"})
    names = [str(n) for n in _cfg(ctx).get("probes") or []]
    probes = [_probe(ctx, name) for name in names] or [{"name": "probes", "ok": False,
                                                       "detail": "autopilot.probes is empty, so nothing was checked"}]
    sha = base_sha(ctx)
    checked = smoke(ctx, sha, timeout)
    ok = all(p["ok"] for p in probes) and not _stops(checked)
    doc = {"schema": SCHEMA, "at": now(), "ok": ok, "base_sha": sha, "probes": probes, "smoke": checked}
    if _stops(checked):
        doc["ask"] = _ask(sha, checked)
    write_json(path, doc)
    return doc


def _max_age(ctx: Context) -> float:
    raw = _cfg(ctx).get("preflight_max_age_minutes", 30)
    value = float(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) else 30.0
    return min(max(value, 0.0), MAX_AGE_MINUTES)


def _stale(ctx: Context, doc: dict) -> bool:
    try:
        age = (parse_time(now()) - parse_time(str(doc.get("at")))).total_seconds() / 60
    except ValueError:
        return True
    return age < 0 or age > _max_age(ctx)


def require(ctx: Context) -> dict:
    """Refuse unattended work until the latest preflight passed; smoke a moved base first."""
    path = ctx.state / "cache" / "preflight.json"
    doc = read_json(path) if path.is_file() else None
    if doc and doc.get("ok") and _stale(ctx, doc):
        doc = run(ctx)  # an old pass proves nothing about now: probe again
    if not doc or not doc.get("ok"):
        failed = [p["name"] for p in (doc or {}).get("probes", []) if not p["ok"]]
        detail = f"failed: {', '.join(failed) or 'smoke'}" if doc else "it has not run"
        helps = ((doc or {}).get("smoke") or {}).get("help")
        raise FactoryError("preflight_required", f"unattended work stays off until factory preflight passes ({detail})"
                           + (f": {helps}" if helps else ""))
    sha = base_sha(ctx)
    if sha != doc.get("base_sha"):
        checked = smoke(ctx, sha)
        if _stops(checked):
            raise FactoryError("red_base" if checked["status"] == "fail" else "untested_base", _ask(sha, checked))
    return doc


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    return run(ctx, args.timeout)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `preflight [--timeout N]`."""
    parser = sub.add_parser("preflight", help="fail-closed probes and the base smoke check before unattended work")
    parser.add_argument("--timeout", type=int, help="seconds for each smoke command; default checks.timeout_seconds")
    parser.set_defaults(func=_handle)

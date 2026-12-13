"""Arm setup for bench/run.py: the factory and pstack installs, and their checks.

Standard library only. The harness calls the claude binary only through claude_cli, and never
in a dry run.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shlex
import subprocess
from pathlib import Path

import pocock as POCOCK
from dockerbox import BenchError, dexec, must, sh
from summary import parse_result

BENCH = Path(__file__).resolve().parents[2]
ROOT = BENCH.parent
# The checkout whose plugin the factory arm installs. Set BENCH_FACTORY_ROOT to another
# worktree to compare plugin versions with the same harness (H26).
FACTORY_ROOT = Path(os.environ.get("BENCH_FACTORY_ROOT") or ROOT).resolve()
MARKETPLACE = "software-factory"
MODULES = ("factory", "factory-design")
FACTORY_SRC = "/opt/factory-src"
# One approved project principle to record before the session (H36): measures the factory
# once a project is past onboarding, since every trial is otherwise a brand-new project.
SEED_PRINCIPLE = os.environ.get("BENCH_FACTORY_SEED_PRINCIPLE", "").strip()


def load_pstack():
    """bench/swe-pro/pstack.py holds pstack's pin and staging; it does not need Harbor."""
    spec = importlib.util.spec_from_file_location("bench_pstack", BENCH / "swe-pro" / "pstack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PSTACK = load_pstack()
TRUST_SCRIPT = """python3 - <<'PY'
import json, pathlib
p = pathlib.Path.home() / ".claude.json"
d = json.loads(p.read_text()) if p.exists() else {}
d.setdefault("projects", {}).setdefault("/work", {})["hasTrustDialogAccepted"] = True
p.write_text(json.dumps(d))
PY"""
LOCAL_MARKETPLACE_SCRIPT = """python3 - <<'PY'
import json, pathlib
p = pathlib.Path("/work/.claude/settings.json")
d = json.loads(p.read_text())
d.setdefault("extraKnownMarketplaces", {})["%s"] = {"source": {"source": "directory", "path": "%s"}}
p.write_text(json.dumps(d, indent=2) + "\\n")
PY""" % (MARKETPLACE, FACTORY_SRC)


def check_marketplace() -> None:
    listed = {p["name"] for p in json.loads((FACTORY_ROOT / ".claude-plugin" / "marketplace.json").read_text())["plugins"]}
    missing = [m for m in MODULES if m not in listed]
    if missing:
        raise BenchError(f"marketplace.json does not list {missing}; the factory arm needs them")


def claude_cli(name: str, args: str, dry_run: bool, timeout: float = 300) -> subprocess.CompletedProcess:
    """The only place the harness itself calls the claude binary. Never reached in a dry run."""
    if dry_run:
        raise BenchError("claude must not run in a dry run")
    return dexec(name, f"claude {args}", timeout=timeout)


def copy_factory_src(name: str) -> None:
    must(dexec(name, f"mkdir -p {FACTORY_SRC}", user="root"), "mkdir factory src")
    for part in (".claude-plugin", "plugins"):
        must(sh(["docker", "cp", str(FACTORY_ROOT / part), f"{name}:{FACTORY_SRC}/{part}"]), f"copy {part}")
    must(dexec(name, f"chmod -R a+rX {FACTORY_SRC}", user="root"), "chmod factory src")


def factory_setup(name: str, dry_run: bool, check: str = "python3 -m pytest -q") -> dict:
    """Install the plugins from this checkout and run the kernel's setup. Not measured. check is the
    project's test command the kernel runs (the website bench passes ./test)."""
    copy_factory_src(name)
    kernel = f"python3 {FACTORY_SRC}/plugins/factory/bin/factory --project /work"
    must(dexec(name, f"{kernel} setup"), "factory setup")
    must(dexec(name, f"{kernel} config set-checks --test {shlex.quote(check)}"), "factory set-checks")
    must(dexec(name, f"{kernel} setup"), "factory setup after set-checks")  # allows the test command
    if SEED_PRINCIPLE:
        must(dexec(name, f"{kernel} intent append --type principle --source developer "
                         f"--text {shlex.quote(SEED_PRINCIPLE)}"), "seed principle")
        must(dexec(name, f"{kernel} intent render"), "render intent")
    # setup declares the marketplace with a GitHub source; point it at the local copy so the
    # session does not re-fetch the published plugins over the code under test.
    must(dexec(name, LOCAL_MARKETPLACE_SCRIPT), "local marketplace source")
    doctor = parse_result(dexec(name, f"{kernel} doctor").stdout)
    info: dict = {"doctor_healthy": doctor.get("healthy"), "doctor_faults": doctor.get("faults"), "plugins": "skipped (dry run)"}
    if not dry_run:
        must(claude_cli(name, f"plugin marketplace add {FACTORY_SRC}", dry_run), "marketplace add")
        for module in MODULES:
            must(claude_cli(name, f"plugin install {module}@{MARKETPLACE} --scope project", dry_run), f"install {module}")
        listed = claude_cli(name, "plugin list --json", dry_run)
        info["plugins"] = listed.stdout.strip()[-4000:]
        info["plugins_ok"] = all(f"{m}@{MARKETPLACE}" in listed.stdout for m in MODULES)
    must(dexec(name, "git add -A && git commit -qm 'factory setup'"), "commit setup")
    return info


def copy_pstack_src(name: str) -> None:
    staged = PSTACK.stage_pstack()
    try:
        must(dexec(name, f"mkdir -p {PSTACK.PSTACK_SRC}", user="root"), "mkdir pstack src")
        for part in (".claude-plugin", "pstack"):
            must(sh(["docker", "cp", str(staged / part), f"{name}:{PSTACK.PSTACK_SRC}/{part}"]), f"copy {part}")
    finally:
        subprocess.run(["rm", "-rf", str(staged)], check=False)
    must(dexec(name, f"chmod -R a+rX {PSTACK.PSTACK_SRC}", user="root"), "chmod pstack src")


def pstack_setup(name: str) -> dict:
    """Install pstack at its pinned commit, project scope, with every role on the session model."""
    copy_pstack_src(name)
    rule = shlex.quote(PSTACK.PSTACK_RULE)
    must(dexec(name, f'mkdir -p "$HOME/.claude/rules" && printf %s {rule} > "$HOME/.claude/rules/pstack-models.md"'), "pstack rule")
    must(claude_cli(name, f"plugin marketplace add {PSTACK.PSTACK_SRC}", False), "pstack marketplace add")
    must(claude_cli(name, f"plugin install pstack@{PSTACK.PSTACK_MARKETPLACE} --scope project", False), "install pstack")
    listed = claude_cli(name, "plugin list --json", False)
    must(dexec(name, "git add -A && git commit -qm 'pstack setup' || true"), "commit setup")
    return {"pstack_commit": PSTACK.PSTACK_COMMIT, "plugins": listed.stdout.strip()[-4000:],
            "plugins_ok": f"pstack@{PSTACK.PSTACK_MARKETPLACE}" in listed.stdout}


def copy_pocock_src(name: str) -> None:
    staged = POCOCK.stage_pocock()
    try:
        must(dexec(name, f"mkdir -p {POCOCK.POCOCK_SRC}", user="root"), "mkdir pocock src")
        must(sh(["docker", "cp", f"{staged}/.", f"{name}:{POCOCK.POCOCK_SRC}"]), "copy pocock")
    finally:
        subprocess.run(["rm", "-rf", str(staged)], check=False)
    must(dexec(name, f"chmod -R a+rX {POCOCK.POCOCK_SRC}", user="root"), "chmod pocock src")


def pocock_setup(name: str) -> dict:
    """Install Matt Pocock's skills at their pinned commit, project scope, from the repo's own
    marketplace. /setup-matt-pocock-skills is interactive and is not run."""
    copy_pocock_src(name)
    plugin = f"{POCOCK.POCOCK_PLUGIN}@{POCOCK.POCOCK_MARKETPLACE}"
    must(claude_cli(name, f"plugin marketplace add {POCOCK.POCOCK_SRC}", False), "pocock marketplace add")
    must(claude_cli(name, f"plugin install {plugin} --scope project", False), "install pocock")
    listed = claude_cli(name, "plugin list --json", False)
    must(dexec(name, "git add -A && git commit -qm 'pocock setup' || true"), "commit setup")
    return {"pocock_commit": POCOCK.POCOCK_COMMIT, "skills": list(POCOCK.POCOCK_SKILLS),
            "plugins": listed.stdout.strip()[-4000:], "plugins_ok": plugin in listed.stdout}


# The entry command each arm's prompt starts with; the task text after it is the same for all.
ENTRIES = {"baseline": "", "factory": "/factory:start", "pstack": PSTACK.PSTACK_ENTRY, "pocock": POCOCK.POCOCK_ENTRY}


def arm_prompt(arm: str, body: str) -> str:
    return f"{ENTRIES[arm]} {body}" if ENTRIES[arm] else body


def arm_setup(name: str, arm: str, factory_check: str | None = None) -> dict | None:
    """Install an arm's plugins in the container; None for the baseline. Not measured."""
    if arm == "factory":
        return factory_setup(name, dry_run=False) if factory_check is None else factory_setup(
            name, dry_run=False, check=factory_check)
    if arm == "pstack":
        return pstack_setup(name)
    if arm == "pocock":
        return pocock_setup(name)
    return None


def arm_restore(name: str, arm: str, fresh_home: bool) -> dict | None:
    """An arm on a new container whose /work already holds its project-scope setup: copy the arm's
    sources back to /opt and, when $HOME is new, register the marketplace and install the plugins
    again. Never commits and never touches /work's git history. None for the baseline."""
    if arm == "baseline":
        return None
    copy = {"factory": copy_factory_src, "pstack": copy_pstack_src, "pocock": copy_pocock_src}[arm]
    copy(name)
    if not fresh_home:
        return {"restored": arm, "reinstalled": False}
    if arm == "factory":
        src, plugins = FACTORY_SRC, [f"{m}@{MARKETPLACE}" for m in MODULES]
    elif arm == "pstack":
        src, plugins = PSTACK.PSTACK_SRC, [f"pstack@{PSTACK.PSTACK_MARKETPLACE}"]
        rule = shlex.quote(PSTACK.PSTACK_RULE)
        must(dexec(name, f'mkdir -p "$HOME/.claude/rules" && printf %s {rule} > "$HOME/.claude/rules/pstack-models.md"'),
             "pstack rule")
    else:
        src, plugins = POCOCK.POCOCK_SRC, [f"{POCOCK.POCOCK_PLUGIN}@{POCOCK.POCOCK_MARKETPLACE}"]
    must(claude_cli(name, f"plugin marketplace add {src}", False), f"{arm} marketplace add")
    for plugin in plugins:
        must(claude_cli(name, f"plugin install {plugin} --scope project", False), f"install {plugin}")
    listed = claude_cli(name, "plugin list --json", False)
    return {"restored": arm, "reinstalled": True, "plugins_ok": all(p in listed.stdout for p in plugins)}


def _preflight(label: str, commit: str, stage) -> str | None:
    try:
        staged = stage()
    except (RuntimeError, subprocess.CalledProcessError, OSError, ValueError) as exc:
        return f"{label} cannot be staged at {commit}: {exc}"
    subprocess.run(["rm", "-rf", str(staged)], check=False)
    return None


def pstack_preflight() -> str | None:
    """None when pstack stages from its pinned clone; otherwise why not. Never calls claude."""
    return _preflight("pstack", PSTACK.PSTACK_COMMIT, lambda: PSTACK.stage_pstack())


def arm_preflight(arms: list[str]) -> str:
    """Why any chosen arm with a pinned clone cannot stage, joined; empty when all can."""
    notes = [pstack_preflight() if "pstack" in arms else None,
             _preflight("pocock", POCOCK.POCOCK_COMMIT, lambda: POCOCK.stage_pocock()) if "pocock" in arms else None]
    return "; ".join(n for n in notes if n)

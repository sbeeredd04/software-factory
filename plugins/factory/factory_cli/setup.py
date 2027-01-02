"""Setup, doctor, repair and uninstall (ARCHITECTURE.md AD-4, AD-5, AD-11; R2, R15).

setup records exactly what it merges into .claude/settings.json in installed.json, so repair
and uninstall are exact. It never writes user-level settings."""

from __future__ import annotations

import argparse
import errno
import json
import subprocess
import sys
from pathlib import Path

from factory_cli import config, fair_base, intent, modules, project, settings, setup_commit
from factory_cli.common import (
    LIVE, MIN_PYTHON, Context, FactoryError, atomic_write, python_version, read_json, shown, write_json,
)
from factory_cli.settings import ENTRY_KEYS, MARKETPLACE_NAME, SETTINGS_DIR, SETTINGS_REL, settings_path

INSTALLED_SCHEMA = 1
PROTECTED_ERRNOS = (errno.EBUSY, errno.EPERM, errno.EROFS, errno.EACCES)  # a write-protected settings file
DEFAULT_REPO = "sbeeredd04/software-factory"
DIRS = ("intent", "tickets", "runs", "cache")
GITIGNORE = "".join(f"{name}\n" for name in LIVE)
OVERRIDES_TEMPLATE = """\
# Project overrides for the Software Factory (ARCHITECTURE.md AD-5).
# This file belongs to the project. Setup creates it once and never rewrites it.
# Set any key from the plugin's defaults.toml; tables merge key by key, other values replace.
# [checks]
# test = ["python3 -m pytest -q"]
# lint = []
"""
RECOMMENDATIONS = [
    "Auto mode allow lists live in user settings (~/.claude/settings.json, key autoMode); project "
    "files cannot set them, so add the factory commands there yourself if you use auto mode.",
    "Project settings cannot set defaultMode; choose the permission mode in user settings or per session.",
]


def _python_version() -> tuple[int, int]:
    return python_version()


def _core_version(ctx: Context) -> str:
    doc = read_json(ctx.plugin_root / ".claude-plugin" / "plugin.json")
    return str(doc.get("version", "unknown")) if isinstance(doc, dict) else "unknown"


def _rel(ctx: Context, path: Path) -> str:
    return shown(ctx, path)


def _blocked_dirs(ctx: Context) -> list[dict]:
    faults = []
    for name in DIRS:
        path = ctx.state / name
        if not path.is_dir() and (path.exists() or path.is_symlink()):
            message = (f"{_rel(ctx, path)} must be a directory. Preserve the entry there and "
                       "confirm how to restore the directory with the project owner.")
            faults.append(_fault("blocked_directory", _rel(ctx, path), message, False))
    return faults


def check_directories(ctx: Context) -> None:
    """Check every required directory before creating a sibling or a checkout lock."""
    if faults := _blocked_dirs(ctx):
        raise FactoryError("blocked_directory", faults[0]["message"])


def ensure_dirs(ctx: Context) -> list[str]:
    """Create the missing dirs under .factory/. Git keeps no empty folder: checking out a branch with no ticket
    committed takes tickets/ away."""
    check_directories(ctx)
    missing = [ctx.state / name for name in DIRS if not (ctx.state / name).is_dir()]
    for path in missing:
        path.mkdir(parents=True, exist_ok=True)
    return [f"{_rel(ctx, path)}/" for path in missing]


def _ensure_state(ctx: Context) -> list[str]:
    """Create missing dirs and files under .factory/; never rewrite one that exists, except to add
    the kernel's missing ignore lines to .factory/.gitignore."""
    created = ensure_dirs(ctx)
    files = {intent.log_path(ctx): "", ctx.state / ".gitignore": GITIGNORE}
    if not config.overrides_path(ctx).exists():
        files[config.overrides_path(ctx)] = OVERRIDES_TEMPLATE + setup_commit.record(ctx)
    for path, text in files.items():
        if not path.exists():
            atomic_write(path, text)
            created.append(_rel(ctx, path))
    _add_ignore_lines(ctx.state / ".gitignore")
    _untrack_runs(ctx)
    return created


def _untrack_runs(ctx: Context) -> None:
    """Stage the removal of run records an older install tracked, so no branch switch changes them;
    the files stay on disk."""
    runs_dir = _rel(ctx, ctx.state / "runs")
    try:
        listed = subprocess.run(["git", "-C", str(ctx.project), "ls-files", "--", runs_dir],
                                capture_output=True, text=True, check=False)
        if listed.returncode == 0 and listed.stdout.strip():
            subprocess.run(["git", "-C", str(ctx.project), "rm", "-r", "-q", "--cached", "--", runs_dir],
                           capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return  # no git: nothing is tracked


def _add_ignore_lines(path: Path) -> None:
    """Append the kernel's ignore lines an older install lacks; keep the director's own lines."""
    text = path.read_text(encoding="utf-8")
    have = set(text.splitlines())
    missing = [line for line in GITIGNORE.splitlines() if line not in have]
    if missing:
        atomic_write(path, text + ("" if text.endswith("\n") or not text else "\n") + "\n".join(missing) + "\n")


def _write_installed(ctx: Context, added: dict, previous: dict | None, base: dict,
                     pending: dict | None = None, *, portable: bool = False) -> bool:
    """Write installed.json with base + added as settings_added, and the settings merge still to apply;
    skip when unchanged."""
    doc = {"schema": INSTALLED_SCHEMA, "core_version": _core_version(ctx),
           "settings_added": settings.union(base, added)}
    if portable or (previous or {}).get("profile") == "portable":
        doc["profile"] = "portable"
    if pending:
        doc["pending_settings"] = pending
    if previous == doc:
        return False
    write_json(project.installed_path(ctx), doc)
    return True


def _marketplace_repo(installed: dict | None) -> str:
    known = (installed or {}).get("settings_added", {}).get("extraKnownMarketplaces", {})
    return known.get(MARKETPLACE_NAME, {}).get("source", {}).get("repo", DEFAULT_REPO)


def active_profile(ctx: Context, *, requested: bool = False) -> str:
    """Resolve settings ownership against the checkout that holds shared state."""
    saved = setup_commit.prior_profile(ctx)
    current = project.read_installed(ctx)
    if current is not None:
        profile = current.get("profile", "claude")
        if (saved and saved != profile) or (requested and profile != "portable"):
            raise FactoryError("profile_conflict", "Restore the original setup profile before changing settings.")
        return profile
    if saved:
        if requested and saved != "portable":
            raise FactoryError("profile_conflict", "Restore the existing Claude installation record.")
        return saved
    if requested:
        return "portable"
    if (ctx.state / ".gitignore").is_file() and intent.log_path(ctx).is_file() and config.overrides_path(ctx).is_file():
        raise FactoryError("profile_conflict", "Installation record missing. Restore it or explicitly select portable setup.")
    return "claude"


def _install(ctx: Context, repo: str, *, portable: bool = False) -> tuple[list[str], dict]:
    """Validate config, installed.json and settings first, then write. Returns (created, added)."""
    settings.check_not_user_level(ctx)
    cfg = config.load(ctx)
    previous = project.read_installed(ctx)
    profile = active_profile(ctx, requested=portable)
    want = settings.wanted_settings(config.defaults(ctx), cfg, repo)
    if profile == "portable":
        created = _ensure_state(ctx)
        if _write_installed(ctx, {}, previous, {}, portable=True) and previous is None:
            created.append(_rel(ctx, project.installed_path(ctx)))
        return created, {**settings.union({}, {}), "pending": None, "profile": "portable"}
    record = (previous or {}).get("settings_added", {})
    base = settings.still_present(record, settings.read_settings(ctx)[0])
    if base["enabledPlugins"] != record.get("enabledPlugins", {}):
        # The plugin entry is gone, so uninstall ran: start afresh, keeping only a .claude/ we made.
        base = {"created": [c for c in record.get("created", []) if c == f"{SETTINGS_DIR}/"
                            and (ctx.project / SETTINGS_DIR).is_dir()]}
    pending_before = (previous or {}).get("pending_settings") or {}
    if pending_before:  # applied by hand since: it is setup's, so uninstall removes it
        base = settings.union(base, settings.still_present(pending_before.get("merge", {}),
                                                          settings.read_settings(ctx)[0]))
    merged, raw, added = settings.plan_settings(ctx, want)
    created = _ensure_state(ctx)
    pending = None
    if SETTINGS_REL in added["created"] or any(added[key] for key in ENTRY_KEYS):
        try:
            settings.write_settings(ctx, merged, raw)
        except OSError as exc:
            if exc.errno not in PROTECTED_ERRNOS:
                raise
            pending, added = _pending(ctx, merged, raw, added, exc), {"created": []}
    if _write_installed(ctx, added, previous, base, pending) and previous is None:
        created.append(_rel(ctx, project.installed_path(ctx)))
    created.extend(path for path in added["created"] if path == SETTINGS_REL)
    return created, {**{key: [] if key in ("allow", "deny") else {} for key in ENTRY_KEYS}, **added,
                     "pending": pending}


def _pending(ctx: Context, merged: dict, raw: str, added: dict, exc: OSError) -> dict:
    """The settings merge a write-protected settings file refused (the Claude Code sandbox protects
    .claude settings files from Bash). Nothing goes around the protection: the agent applies it with
    the Edit or Write tool, which asks through permission rules, or the director does."""
    text = json.dumps(merged, indent=settings._indent_of(raw), ensure_ascii=False)
    return {
        "path": SETTINGS_REL, "errno": errno.errorcode.get(exc.errno or 0, str(exc.errno)),
        "merge": added,
        "content": text + ("\n" if not raw or raw.endswith("\n") else ""),
        "next_step": (f"{SETTINGS_REL} is write-protected for shell commands (the Claude Code sandbox protects "
                      ".claude settings files). Write 'content' to it with the Write tool, or add the 'merge' "
                      "entries with the Edit tool, or ask the director to; then run factory setup again to record it."),
    }


def _cmd_setup(args: argparse.Namespace, ctx: Context) -> dict:
    created, added = _install(ctx, args.marketplace_repo, portable=args.portable)
    result = {"created": created, "merged": {key: added[key] for key in ENTRY_KEYS}, "trunk": setup_commit.trunk(ctx)}
    if added.get("profile"):
        result["profile"] = added["profile"]
    if added["pending"]:
        result["pending_settings"] = added["pending"]
    elif args.commit:
        result["committed"] = setup_commit.commit(ctx)
    return result


def _fault(code: str, path: str, message: str, repair: bool) -> dict:
    return {"code": code, "path": path, "message": message, "repair": repair}


def _missing_files(ctx: Context, portable: bool = False) -> list[dict]:
    required = [*(ctx.state / name for name in DIRS), config.overrides_path(ctx), project.installed_path(ctx),
                intent.log_path(ctx), ctx.state / ".gitignore"]
    if not portable:
        required.append(settings_path(ctx))
    blocked = _blocked_dirs(ctx)
    occupied = {fault["path"] for fault in blocked}
    if _rel(ctx, intent.log_path(ctx).parent) in occupied:
        required.remove(intent.log_path(ctx))  # The log cannot be inspected until its parent is restored.
    return blocked + [_fault("missing_file", _rel(ctx, path), f"{_rel(ctx, path)} is missing", True)
                      for path in required if not path.exists() and _rel(ctx, path) not in occupied]


def _config_faults(ctx: Context) -> list[dict]:
    rel = _rel(ctx, config.overrides_path(ctx))
    try:
        unknown = config.unknown_keys(ctx)
    except FactoryError as exc:
        return [_fault("corrupt_config", rel, exc.message, False)]
    return [_fault("unknown_key", rel, f"overrides set {key}, which the defaults do not define", False)
            for key in unknown]


def _trunk_faults(ctx: Context) -> list[dict]:
    try:
        gone = setup_commit.trunk_gone(ctx)
    except FactoryError:
        return []  # reported as corrupt_config, or no git
    return [_fault("missing_trunk", _rel(ctx, config.overrides_path(ctx)), gone, False)] if gone else []


def _director_faults(ctx: Context) -> list[dict]:
    """The director's authority.toml: reported, never rewritten (only the director edits it)."""
    try:
        config.director_table(ctx)
    except FactoryError as exc:
        return [_fault("corrupt_grants", _rel(ctx, ctx.state / config.GRANTS_FILE),
                       f"{exc.message}; until the director fixes it nothing is granted and every session is unattended",
                       False)]
    try:
        ignored = config.ignored_integration_branch(ctx)
    except FactoryError:
        return []  # reported as corrupt_config
    if ignored:
        return [_fault("ignored_override", _rel(ctx, config.overrides_path(ctx)),
                       f"overrides set run.integration_branch = '{ignored}', which is ignored: the guard and land use "
                       f"'{config.integration_branch(ctx)}'; only .factory/authority.toml [run] can set it", False)]
    return []


def _override_faults(ctx: Context) -> list[dict]:
    """Overrides that weaken the guard or open all of Bash: reported, never repaired."""
    try:
        base, cfg = config.defaults(ctx), config.load(ctx)
        allow = settings.project_allow(cfg, base.get("permissions", {}))
    except FactoryError:
        return []  # reported as corrupt_config
    rel = _rel(ctx, config.overrides_path(ctx))
    faults = [_fault("unsafe_override", rel, f"overrides allow every Bash command ({rule}); list exact commands", False)
              for rule in settings.broad_rules(allow)]
    guard = cfg.get("guard", {}) if isinstance(cfg.get("guard"), dict) else {}
    for key in ("protect_default_branch", "rm_outside_repo"):
        if guard.get(key) is False:
            faults.append(_fault("unsafe_override", rel, f"overrides turn off guard.{key}; remove that line", False))
    return faults


def _installed_faults(ctx: Context, portable: bool = False) -> list[dict]:
    faults: list[dict] = []
    try:
        if not portable:
            settings.read_settings(ctx)
    except FactoryError as exc:
        faults.append(_fault("corrupt_config", SETTINGS_REL, exc.message, False))
    rel = _rel(ctx, project.installed_path(ctx))
    try:
        installed = project.read_installed(ctx)
    except FactoryError as exc:
        return [*faults, _fault("corrupt_config", rel, exc.message, False)]
    have, want = (installed or {}).get("core_version"), _core_version(ctx)
    if installed is not None and have != want:
        faults.append(_fault("version_mismatch", rel, f"installed {have}, plugin is {want}", True))
    return faults


def _pending_faults(ctx: Context) -> list[dict]:
    """A settings merge setup could not write (a write-protected settings file) and nobody applied yet."""
    try:
        installed = project.read_installed(ctx) or {}
        pending = installed.get("pending_settings")
    except FactoryError:
        return []  # reported as corrupt_config
    if not pending:
        return []
    reason = f"setup could not write {SETTINGS_REL} ({pending.get('errno')})"
    if installed.get("core_version") != _core_version(ctx):
        action = "leave pending settings unchanged until the project owner resolves the version mismatch."
    else:
        action = "apply installed.json pending_settings with the Edit or Write tool, then run factory setup"
    return [_fault("settings_pending", SETTINGS_REL, f"{reason}; {action}", False)]


def _settings_drift(ctx: Context) -> list[dict]:
    """Profile entries setup would add again: a removed allow or deny rule, or plugin enablement."""
    if project.installed_path(ctx).is_file() is False or not settings_path(ctx).is_file():
        return []  # not set up, or reported as missing_file
    try:
        installed = project.read_installed(ctx)
        want = settings.wanted_settings(config.defaults(ctx), config.load(ctx), _marketplace_repo(installed))
        added = settings.plan_settings(ctx, want)[2]
    except FactoryError:
        return []  # reported as corrupt_config or unsafe_override
    missing = [f"{key}: {name}" for key in ENTRY_KEYS for name in (added.get(key) or [])]
    return [_fault("settings_drift", SETTINGS_REL, f"setup's profile is missing {entry}", True) for entry in missing]


def _render_faults(ctx: Context) -> list[dict]:
    path = intent.render_path(ctx)
    if not path.is_file():
        return []
    try:
        expected = intent.render(ctx)
    except FactoryError as exc:
        return [_fault("corrupt_config", _rel(ctx, intent.log_path(ctx)), exc.message, False)]
    if path.read_text(encoding="utf-8") == expected:
        return []
    return [_fault("edited_render", _rel(ctx, path), "INTENT.md differs from its render of log.jsonl", True)]


def _dependency_faults(root: Path) -> list[dict]:
    try:
        result = modules.check(root)
    except FactoryError:
        return []  # no marketplace beside the plugin (installed from cache): nothing to check
    return [_fault("missing_dependency", problem["plugin"], problem["message"], False)
            for problem in result["problems"] if problem["code"] == "missing_dependency"]


def _base_revert_faults(ctx: Context) -> list[dict]:
    """A base run killed inside its window leaves the change's files reverted, with a journal."""
    try:
        manifest = fair_base.pending(ctx)
    except FactoryError as exc:
        return [_fault("corrupt_state", _rel(ctx, fair_base.journal_dir(ctx)), exc.message, False)]
    if manifest is None:
        return []
    count = len(manifest.get("paths", []))
    return [_fault("base_revert_pending", _rel(ctx, fair_base.journal_dir(ctx)),
                   f"a verify base run left {count} changed files reverted; repair restores them", True)]


def diagnose(ctx: Context, modules_root: Path | None = None, *, local_only: bool = False) -> dict:
    """Every fault at once, plus static user-level recommendations."""
    mismatch = []
    try:
        portable = active_profile(ctx) == "portable"
    except FactoryError as exc:
        portable = False
        if exc.code == "profile_conflict" or _readable_installed(ctx) is not None:
            mismatch.append(_fault("profile_conflict", _rel(ctx, project.installed_path(ctx)), exc.message, False))
    drift = [] if portable else _settings_drift(ctx)
    faults = [*_missing_files(ctx, portable), *_config_faults(ctx), *([] if local_only else _trunk_faults(ctx)),
              *_director_faults(ctx),
              *_override_faults(ctx), *_installed_faults(ctx, portable), *drift, *_pending_faults(ctx),
              *_render_faults(ctx), *_base_revert_faults(ctx), *mismatch]
    faults.extend(_dependency_faults(modules_root or ctx.plugin_root.parent.parent))
    major, minor = _python_version()
    if (major, minor) < MIN_PYTHON:
        message = f"Python {major}.{minor} is older than {'.'.join(map(str, MIN_PYTHON))}"
        faults.append(_fault("python_version", sys.executable, message, False))
    if portable:
        return {"healthy": not faults, "faults": faults, "profile": "portable",
                "recommendations": ["Kernel checks only. Use sstack readiness to review principles, features and verification gaps. Host hooks, permissions and independent review are unverified."]}
    return {"healthy": not faults, "faults": faults, "recommendations": list(RECOMMENDATIONS)}


def _doctor(ctx: Context, modules_root: Path | None) -> dict:
    report = diagnose(ctx, modules_root)
    faults = report["faults"]
    for fault in faults:
        if fault["code"] != "version_mismatch":
            continue
        fault["message"] += ". Use a trusted CLI matching the project. Setup and repair record the loaded version."
        if len(faults) == 1:
            refresh = ("use sstack setup --portable" if report.get("profile") == "portable"
                       else "leave setup to the Claude project owner")
            fault["message"] += f" For an authorized version change, {refresh}. Recheck with sstack doctor."
    return report


def require_healthy(ctx: Context) -> None:
    """Refuse where the set-up is missing or broken. A command that asks this before its first write leaves nothing behind in a
    folder that is no project."""
    report = diagnose(ctx)
    if not report["healthy"]:
        codes = {fault["code"] for fault in report["faults"]}
        if "version_mismatch" in codes:
            action = "check the intended version with sstack doctor before changing setup."
        elif ctx.prog == "sstack":
            action = "check sstack help and sstack doctor before changing setup."
        else:
            action = "run factory:setup, then this command again."
        raise FactoryError("unhealthy", f"project is not healthy ({', '.join(sorted(codes))}); {action}"
                           f"{project.elsewhere(ctx)}")


def _readable_installed(ctx: Context) -> dict | None:
    try:
        return project.read_installed(ctx)
    except FactoryError:
        return None


def run_repair(ctx: Context, modules_root: Path | None = None) -> dict:
    """Fix what is repairable; corrupt or project-owned files are reported, never rewritten."""
    settings.check_not_user_level(ctx)
    before = diagnose(ctx, modules_root)["faults"]
    codes = {fault["code"] for fault in before}
    if "profile_conflict" in codes or "blocked_directory" in codes:
        return {"repaired": [], "remaining": before}
    if project.installed_path(ctx).exists() or "corrupt_config" in codes:
        _ensure_state(ctx)
    if "base_revert_pending" in codes and (found := fair_base.recover(ctx)):
        before = [{**fault, "message": fair_base.told(found)} if fault["code"] == "base_revert_pending" else fault for fault in before]
    if "edited_render" in codes:
        atomic_write(intent.render_path(ctx), intent.render(ctx))
    unsafe = any(fault["code"] == "unsafe_override" and "allow every" in fault["message"] for fault in before)
    if "corrupt_config" not in codes and not unsafe:
        _install(ctx, _marketplace_repo(project.read_installed(ctx)))
    elif (previous := _readable_installed(ctx)) is not None:  # skip only the settings merge
        _write_installed(ctx, {}, previous, previous.get("settings_added", {}))
    after = diagnose(ctx, modules_root)["faults"]
    still = {(fault["code"], fault["path"]) for fault in after}
    repaired = [fault for fault in before if (fault["code"], fault["path"]) not in still]
    return {"repaired": repaired, "remaining": after}


def run_uninstall(ctx: Context) -> dict:
    """Remove exactly settings_added from settings.json; leave .factory/ untouched."""
    settings.check_not_user_level(ctx)
    installed = project.read_installed(ctx)
    if installed is None:
        raise FactoryError("not_installed", "no .factory/installed.json; nothing to uninstall")
    if active_profile(ctx) == "portable":
        return {"removed": settings.union({}, {})}
    added = installed.get("settings_added", {})
    doc, raw = settings.read_settings(ctx)
    removed = settings.strip_entries(doc or {}, added)
    if doc is None:
        return {"removed": {**removed, "created": []}}
    removed["created"] = settings.drop_created(doc, added.get("created", []))
    if not doc and SETTINGS_REL in added.get("created", []):
        settings_path(ctx).unlink()
        removed["created"].append(SETTINGS_REL)
        claude_dir = ctx.project / SETTINGS_DIR
        if f"{SETTINGS_DIR}/" in added.get("created", []) and not any(claude_dir.iterdir()):
            claude_dir.rmdir()
            removed["created"].append(f"{SETTINGS_DIR}/")
    elif any(removed.values()):
        settings.write_settings(ctx, doc, raw)
    return {"removed": removed}


def register(sub: argparse._SubParsersAction) -> None:
    """Add setup, doctor, repair and uninstall."""
    setup = sub.add_parser("setup", help="create .factory/ and merge project settings")
    setup.add_argument("--portable", action="store_true", help="set up the kernel without managing host settings")
    setup.add_argument("--marketplace-repo", default=DEFAULT_REPO, help="marketplace GitHub owner/repo")
    setup.add_argument("--commit", action="store_true", help="then make one local commit of setup's own files on the current "
                       "branch: once, attended, never pushed")
    setup.set_defaults(func=_cmd_setup)
    for name, run in (("doctor", _doctor), ("repair", run_repair)):
        parser = sub.add_parser(name, help=f"{name} the project setup")
        parser.add_argument("--modules-root", type=Path, help="marketplace root for the dependency check")
        parser.set_defaults(func=lambda args, ctx, run=run: run(ctx, args.modules_root))
    uninstall = sub.add_parser("uninstall", help="remove exactly what setup added to settings.json")
    uninstall.set_defaults(func=lambda args, ctx: run_uninstall(ctx))

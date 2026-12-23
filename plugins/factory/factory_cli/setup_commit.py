"""`factory setup --commit`: one local commit of setup's own files, so that the first run can finish (AD-11).

Verify holds a change for a person when its diff holds .claude/settings.json or .factory/overrides.toml. Until setup's files
are committed every change holds them, so `factory begin` refuses first and names this command. It works once, in the
director's own session, and takes only what setup wrote: anything else in those files, and any later change to them, is
the director's and is held as before. It never pushes.
"""

from __future__ import annotations

import copy
import json
import subprocess

from factory_cli import config, project, settings
from factory_cli.common import Context, FactoryError

INSTALLED = ".factory/installed.json"
OVERRIDES = ".factory/overrides.toml"
FILES = (settings.SETTINGS_REL, ".factory/.gitignore", INSTALLED, ".factory/intent/log.jsonl", OVERRIDES)
HELD = {settings.SETTINGS_REL, OVERRIDES}  # what verify holds a change for
MESSAGE = "chore(factory): set up"
_WRITTEN = {"checks": {"test", "lint"}, "run": {"default_branch"}}  # the override keys setup and set-checks write


def _git(ctx: Context, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc


def has_commit(ctx: Context) -> bool:
    return _git(ctx, "rev-parse", "--verify", "--quiet", "HEAD").returncode == 0


def trunk(ctx: Context) -> str:
    """The branch the repository starts from: the one the remote names, else main, master or the integration branch,
    else the one checked out."""
    remote = _git(ctx, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").stdout.strip()
    if remote:
        return remote.removeprefix("origin/")
    for name in filter(None, ("main", "master", config.load(ctx)["run"].get("integration_branch"))):
        if any(_git(ctx, "show-ref", "--verify", "--quiet", f"{where}/{name}").returncode == 0
               for where in ("refs/heads", "refs/remotes/origin")):
            return name
    return _git(ctx, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()


def waiting(ctx: Context) -> list[str]:
    """Setup's files that no commit holds yet; none once the set-up was committed, and none that git ignores."""
    if _git(ctx, "cat-file", "-e", f"HEAD:./{INSTALLED}").returncode == 0:
        return []
    return [name for name in FILES if _git(ctx, "status", "--porcelain", "--untracked-files=all", "--", name).stdout.strip()]


def _not_setups(ctx: Context) -> list[str]:
    """The files that hold more than setup wrote."""
    found = []
    doc = copy.deepcopy(settings.read_settings(ctx)[0] or {})
    added = (project.read_installed(ctx) or {}).get("settings_added", {})
    settings.strip_entries(doc, added)
    settings.drop_created(doc, added.get("created", []))
    before = _git(ctx, "show", f"HEAD:./{settings.SETTINGS_REL}")
    try:
        same = doc == (json.loads(before.stdout) if before.returncode == 0 else {})
    except json.JSONDecodeError:
        same = False
    if not same:
        found.append(settings.SETTINGS_REL)
    own = config.overrides(ctx)
    if any(not isinstance(table, dict) or set(table) - _WRITTEN.get(name, set()) for name, table in own.items()):
        found.append(OVERRIDES)
    return found


def commit(ctx: Context) -> dict:
    """Commit what waiting() names on the current branch. Returns {branch, files, sha}; no files when there is nothing to do."""
    if project.unattended(ctx):
        raise FactoryError("attended_only", "setup's files are committed in the director's own session, not in an unattended one")
    files, branch = waiting(ctx), _git(ctx, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip() or None
    if not files:
        return {"branch": branch, "files": [], "sha": None}
    if foreign := _not_setups(ctx):
        raise FactoryError("not_setups", f"{' and '.join(foreign)} holds more than setup wrote, so the director commits it; "
                           "nothing was committed")
    for args in (("add", "--", *files), ("commit", "--quiet", "-m", MESSAGE, "--only", "--", *files)):
        done = _git(ctx, *args)
        if done.returncode != 0:
            _git(ctx, "rm", "--cached", "--quiet", "--ignore-unmatch", "--", *(name for name in files if not _tracked(ctx, name)))
            raise FactoryError("git_failed", f"git {args[0]} failed: {(done.stderr + done.stdout).strip()}")
    return {"branch": branch, "files": files, "sha": _git(ctx, "rev-parse", "HEAD").stdout.strip()}


def _tracked(ctx: Context, name: str) -> bool:
    return _git(ctx, "cat-file", "-e", f"HEAD:./{name}").returncode == 0


def require(ctx: Context) -> None:
    """Refuse a new run that could not finish, before anything of it is written."""
    if not has_commit(ctx):
        raise FactoryError("no_commit", "the project has no commit to start from. Run factory setup --commit, which makes "
                           "the first one from setup's own files, then factory begin again")
    held = HELD.intersection(waiting(ctx))
    if held:
        raise FactoryError("setup_uncommitted", f"{' and '.join(sorted(held))} is not committed, and verify would hold every "
                           "change for that. Run factory setup --commit (one local commit of setup's own files), then "
                           "factory begin again")

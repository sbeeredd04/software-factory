"""`factory setup --commit`: one local commit of setup's own files, so that the first run can finish (AD-11).

Verify holds a change for a person when its diff holds .claude/settings.json or .factory/overrides.toml. Until setup's files
are committed every change holds them, so `factory begin` refuses first and names this command. It works once, in the
director's own session, and takes only what setup wrote: anything else in those files, and any later change to them, is
the director's and is held as before. It never pushes.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
from pathlib import PurePosixPath

from factory_cli import config, facts, project, settings
from factory_cli.common import Context, FactoryError, changes

INSTALLED = ".factory/installed.json"
OVERRIDES = ".factory/overrides.toml"
FILES = (settings.SETTINGS_REL, ".factory/.gitignore", INSTALLED, ".factory/intent/log.jsonl", OVERRIDES)
HELD = {settings.SETTINGS_REL, OVERRIDES}  # what verify holds a change for
MESSAGE = "chore(factory): set up"
_WRITTEN = {"checks": {"test", "lint"}, "run": {"default_branch"}}  # the override keys setup and set-checks write
REMOTE_SECONDS = 20
_NAME_IT = 'Set default_branch = "NAME" under [run] in .factory/overrides.toml.'
RECORD = """
[run]
# The branch this repository starts from, as setup found it.
default_branch = {}
"""


def _git(ctx: Context, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False,
                              env={**os.environ, **env})
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc


def has_commit(ctx: Context) -> bool:
    return _git(ctx, "rev-parse", "--verify", "--quiet", "HEAD").returncode == 0


def from_remote(ctx: Context, *args: str) -> str | None:
    """What a git command that asks the remote prints; None when no answer comes: no such remote, no network, too slow."""
    try:
        done = subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False,
                              timeout=REMOTE_SECONDS, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def remotes(ctx: Context) -> list[str]:
    return _git(ctx, "remote").stdout.split()


def remote(ctx: Context) -> str | None:
    """The remote that finished work goes to: origin when there is one, else the only one there is. None without one, and
    with several of which none is origin, since nothing tells which."""
    found = remotes(ctx)
    return "origin" if "origin" in found else found[0] if len(found) == 1 else None


def branches(ctx: Context) -> tuple[dict[str, str], dict[str, str], str]:
    """(the branches here, the remote's as last fetched, each with its tip, and the one the remote starts from). git leaves
    out a remote HEAD whose branch is gone, as it is after a rename on the server."""
    here, there, head = {}, {}, ""
    name = remote(ctx)
    theirs = f"refs/remotes/{name}/"
    listed = _git(ctx, "for-each-ref", "--format=%(refname) %(objectname) %(symref)", "refs/heads", *([theirs] if name else []))
    for ref, tip, points_at in (line.split(" ") for line in listed.stdout.splitlines()):
        if ref == f"{theirs}HEAD":
            head = points_at.removeprefix(theirs)
        elif ref.startswith("refs/heads/"):
            here[ref.removeprefix("refs/heads/")] = tip
        else:
            there[ref.removeprefix(theirs)] = tip
    return here, there, head


def trunks(ctx: Context) -> list[str]:
    """The branches this repository may start from, the likeliest first: the one overrides.toml names, the one the remote
    starts from and the shipped default, as far as they exist here or on the remote; else main, master, the integration
    branch or the remote's only one. Never the one checked out, which may be a run's own. It asks no server, since the guard
    calls it. A main or master that the remote no longer has comes last: it is the old name of the trunk there."""
    own, run = config.overrides(ctx).get("run"), config.load(ctx)["run"]
    here, there, head = branches(ctx)
    recorded = own.get("default_branch") if isinstance(own, dict) else None
    found = [name for name in (recorded, head, run["default_branch"]) if name in here or name in there]
    usual = [name for name in ("main", "master", run.get("integration_branch")) if name in here or name in there]
    pushed = [name for name in there if not name.startswith("factory/")]  # less the runs' own
    renamed = [name for name in ("main", "master") if there and name in here and name not in there]
    return list(dict.fromkeys([*(found or usual[:1] or (pushed if len(pushed) == 1 else [run["default_branch"]])), *renamed]))


def _checked_out(ctx: Context) -> str:
    """The branch checked out here, also before its first commit; "" on a detached HEAD."""
    return _git(ctx, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()


def _exists(ctx: Context, name: str) -> bool | None:
    """Whether a branch of that name is here or on the remote, also one nobody fetched; None when the remote does not answer."""
    here, there, _head = branches(ctx)
    if name in here or name in there or name == _checked_out(ctx):
        return True
    where = remote(ctx)
    if not where:
        return False
    answer = from_remote(ctx, "ls-remote", where, f"refs/heads/{name}")
    return None if answer is None else bool(answer)


def _start(ctx: Context) -> str:
    """The branch to record: the one the server starts from, else the likeliest known here, else the one checked out. That
    last one is a guess, so setup says which it took (trunk)."""
    served = (from_remote(ctx, "ls-remote", "--symref", remote(ctx) or "origin", "HEAD") or "").partition("ref: refs/heads/")[2]
    if served:
        return served.partition("\t")[0]
    likeliest = trunks(ctx)[0]
    return likeliest if _exists(ctx, likeliest) else _checked_out(ctx)


def trunk(ctx: Context) -> dict:
    """{branch, note}: what setup tells the director about the branch this repository starts from; no branch when none is found."""
    try:
        name, why = trunks(ctx)[0], _refusal(ctx) or "nothing tells which one this repository starts from"
        found = _exists(ctx, name)
    except FactoryError as exc:  # no git, or a config that does not parse
        found, why = False, exc.message
    if not found:
        return {"branch": None, "note": f"No branch is protected: {why}. {_NAME_IT}"}
    return {"branch": name, "note": f"'{name}' is taken for the branch this repository starts from: the guard refuses commits and "
            f"pushes to it. If it is another one: {_NAME_IT}"}


def trunk_gone(ctx: Context) -> str | None:
    """What doctor says about a recorded default branch that is neither here nor on the server; None while the server does
    not answer."""
    run = config.overrides(ctx).get("run")
    name = run.get("default_branch") if isinstance(run, dict) else None
    if not name or _refusal(ctx) or _exists(ctx, name) is not False:
        return None
    return f"run.default_branch is '{name}', and no such branch exists here or on the remote. {_NAME_IT}"


def record(ctx: Context) -> str:
    """The table a new overrides.toml names the default branch in; "" when this repository starts from the shipped one."""
    try:
        name = _start(ctx)
    except FactoryError:
        name = ""  # no git
    shipped = (config.defaults(ctx).get("run") or {}).get("default_branch")
    return RECORD.format(json.dumps(name)) if name and name != shipped else ""


def waiting(ctx: Context) -> list[str]:
    """Setup's files that no commit holds yet; none once the set-up was committed, and none that git ignores."""
    if _git(ctx, "cat-file", "-e", f"HEAD:./{INSTALLED}").returncode == 0:
        return []
    return [name for name in FILES if _git(ctx, "status", "--porcelain", "--untracked-files=all", "--", name).stdout.strip()]


def _not_setups(ctx: Context) -> list[str]:
    """The files that hold more than setup wrote."""
    found = []
    added = (project.read_installed(ctx) or {}).get("settings_added", {})
    before = _git(ctx, "show", f"HEAD:./{settings.SETTINGS_REL}")
    try:
        committed = json.loads(before.stdout) if before.returncode == 0 else {}
    except json.JSONDecodeError:
        committed = None
    # less setup's entries on both sides: the commit may hold them already, when the director committed the file after setup
    docs = [copy.deepcopy(settings.read_settings(ctx)[0] or {}), committed if isinstance(committed, dict) else {}]
    for doc in docs:
        settings.strip_entries(doc, added)
        settings.drop_created(doc, added.get("created", []))
    if not isinstance(committed, dict) or docs[0] != docs[1]:
        found.append(settings.SETTINGS_REL)
    own = config.overrides(ctx)
    if any(not isinstance(table, dict) or set(table) - _WRITTEN.get(name, set()) for name, table in own.items()):
        found.append(OVERRIDES)
    return found


def _is_code(name: str) -> bool:
    return PurePosixPath(name).suffix.lower() in facts.CODE and not name.startswith(".factory/")


def _refusal(ctx: Context) -> str:
    """What git says when it does not work here; "" when it does."""
    done = _git(ctx, "rev-parse", "--git-dir", LC_ALL="C")
    return "" if done.returncode == 0 else done.stderr.strip()


def _startable(ctx: Context) -> None:
    """Refuse where no run can start, even after setup's commit: without a repository, and where no commit holds the
    project's own files, or one holds a README and none of the code beside it. A run's change is what differs from the
    commit it starts from, so each of those files would count as the first run's change and an old test as its proof."""
    refused = _refusal(ctx)
    if refused and "not a git repository (or any" not in refused:
        raise FactoryError("git_failed", f"git does not work in {ctx.project}: {refused}")
    if refused:
        raise FactoryError("no_repository", f"{ctx.project} is no git repository, and a run starts from a commit and ends in "
                           "one. Ask the director to run git init there and to commit the project as it is, then factory "
                           "begin again")
    own = [name for _state, name in changes(ctx.project) if name not in FILES and not name.startswith((".factory/", "../"))]
    said = "the project has no commit yet, and its own files are in none"
    if has_commit(ctx):
        held = any(map(_is_code, _git(ctx, "ls-tree", "-r", "--name-only", "-z", "HEAD").stdout.split("\0")))
        own, said = [] if held else list(filter(_is_code, own)), "no commit holds the code of the project yet"
    if own:
        raise FactoryError("no_commit", f"{said}: {', '.join(own[:5])}{' and others' if len(own) > 5 else ''}. Setup commits only "
                           "its own files, so ask the director to commit the project as it is first (git add -A, then git "
                           "commit), then factory begin again")


def commit(ctx: Context) -> dict:
    """Commit what waiting() names on the current branch. Returns {branch, files, sha}; no files when there is nothing to do."""
    if project.unattended(ctx):
        raise FactoryError("attended_only", "setup's files are committed in the director's own session, not in an unattended one")
    _startable(ctx)
    files, branch = waiting(ctx), _checked_out(ctx) or None
    if not files:
        return {"branch": branch, "files": [], "sha": None}
    if foreign := [name for name in _not_setups(ctx) if name in files]:  # one that is committed or ignored does not wait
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


def lost(ctx: Context, commit: str) -> list[str]:
    """Setup's files that the commit checked out here holds and that one does not."""
    held = [set(_git(ctx, "ls-tree", "-r", "--name-only", where, "--", *FILES).stdout.splitlines()) for where in ("HEAD", commit)]
    return sorted(held[0] - held[1])


def keeps(ctx: Context, commit: str) -> None:
    """Refuse to move the checkout to a commit that lacks setup's files this one holds: the run would lose its checks and
    the session its settings, and verify would pass what the project's own lint refuses."""
    if missing := lost(ctx, commit):
        raise FactoryError("base_without_setup", f"{commit[:12]} does not hold {', '.join(missing)}, which the commit checked "
                           "out here does, so a run that works there would lose the set-up. The checkout was not moved. Start "
                           "from a commit that holds them, or ask the director to merge the set-up into that branch")


def require(ctx: Context) -> None:
    """Refuse a new run that could not finish, before anything of it is written."""
    _startable(ctx)
    if not has_commit(ctx):
        raise FactoryError("no_commit", "the project has no commit to start from. Run factory setup --commit, which makes "
                           "the first one from setup's own files, then factory begin again")
    held = HELD.intersection(waiting(ctx))
    if held:
        raise FactoryError("setup_uncommitted", f"{' and '.join(sorted(held))} is not committed, and verify would hold every "
                           "change for that. Run factory setup --commit (one local commit of setup's own files), then "
                           "factory begin again")

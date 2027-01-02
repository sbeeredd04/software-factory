"""`factory setup --commit`: one local commit of what `factory setup` and `factory config set-checks` wrote (AD-11).

Verify holds a change for a person when its diff holds .claude/settings.json or .factory/overrides.toml. While the lines that the
kernel wrote there are in no commit every change holds them, so `factory begin` refuses first and names this command. It works
in the director's own session, and takes a file only while that holds nothing but what the kernel wrote: any other line is the
director's to commit, and until then verify holds each change for it. It never pushes.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
from pathlib import PurePosixPath

from factory_cli import config, facts, override_checks, project, settings
from factory_cli.common import LIVE, STATE_DIR, Context, FactoryError, changes, git_names, run_git

INSTALLED = ".factory/installed.json"
OVERRIDES, IGNORES, INTENT = f"{STATE_DIR}/{config.OVERRIDES_FILE}", ".factory/.gitignore", ".factory/intent/log.jsonl"
CHECKOUT_CONFIG = (OVERRIDES, f"{STATE_DIR}/{config.GRANTS_FILE}")
FILES = (settings.SETTINGS_REL, IGNORES, INSTALLED, INTENT, OVERRIDES)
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


def remote(ctx: Context, known: list[str] | None = None) -> str | None:
    """The remote that finished work goes to: origin when there is one, else the only one there is. None without one, and
    with several of which none is origin, since nothing tells which."""
    found = remotes(ctx) if known is None else known
    return "origin" if "origin" in found else found[0] if len(found) == 1 else None


Branches = tuple[dict[str, str], dict[str, str], str]


def branches(ctx: Context, known: list[str] | None = None) -> Branches:
    """(the branches here, the remote's as last fetched, each with its tip, and the one the remote starts from). git leaves
    out a remote HEAD whose branch is gone, as it is after a rename on the server."""
    here, there, head = {}, {}, ""
    name = remote(ctx, known)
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


def trunks(ctx: Context, tips: Branches | None = None) -> list[str]:
    """The branches this repository may start from, the likeliest first: the one overrides.toml names, the one the remote
    starts from and the shipped default, as far as they exist here or on the remote; else main, master, the integration
    branch or the remote's only one. Never the one checked out, which may be a run's own. It asks no server, since the guard
    calls it. A main or master that the remote no longer has comes last: it is the old name of the trunk there."""
    own, run = config.overrides(ctx).get("run"), config.load(ctx)["run"]
    here, there, head = tips or branches(ctx)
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
    """Setup's files with lines that no commit holds yet, less those that git ignores. The intent log is one only while it is
    new: what is recorded there later is no set-up."""
    changed = {name for _state, name in changes(ctx.project)}
    if settings.SETTINGS_REL in changed and project.portable(ctx):
        changed.remove(settings.SETTINGS_REL)
    return [name for name in FILES if name in changed and not (name == INTENT and _tracked(ctx, INSTALLED))]


def _held(ctx: Context, name: str) -> str | None:
    """The file as the commit checked out has it."""
    found = _git(ctx, "show", f"HEAD:./{name}")
    return found.stdout if found.returncode == 0 else None


def prior_profile(ctx: Context) -> str | None:
    """When the installation record is missing, keep the committed host choice."""
    home = Context(project=ctx.home, plugin_root=ctx.plugin_root) if ctx.lane else ctx
    raw = _held(home, INSTALLED)
    if raw is None:
        return None
    try:
        saved = json.loads(raw)
        if isinstance(saved, dict) and "profile" not in saved:
            return "claude"
        if isinstance(saved, dict) and saved.get("profile") == "portable":
            return "portable"
    except ValueError:
        pass
    raise FactoryError("corrupt_json", "Restore a valid installation profile before setup.")


def _settings_theirs(ctx: Context) -> bool:
    added = (project.read_installed(ctx) or {}).get("settings_added", {})
    # less setup's entries on both sides: the commit may hold them already, when the director committed the file after setup
    docs = [copy.deepcopy(settings.read_settings(ctx)[0] or {}), json.loads(_held(ctx, settings.SETTINGS_REL) or "{}")]
    for doc in docs:
        settings.strip_entries(doc, added)
        settings.drop_created(doc, added.get("created", []))
    return docs[0] != docs[1]


def _overrides_theirs(ctx: Context) -> bool:
    """Once a commit holds the file only set-checks writes to it, so what it makes of that one is known to the letter."""
    before = _held(ctx, OVERRIDES)
    if before is not None:
        return not override_checks.wrote(before, (ctx.project / OVERRIDES).read_text(encoding="utf-8"))
    return any(not isinstance(table, dict) or set(table) - _WRITTEN.get(name, set()) for name, table in config.overrides(ctx).items())


def _ignores_theirs(ctx: Context) -> bool:
    now = (ctx.project / IGNORES).read_text(encoding="utf-8")
    return not set(now.splitlines()).symmetric_difference((_held(ctx, IGNORES) or "").splitlines()) <= set(LIVE)


def _not_setups(ctx: Context, files: list[str]) -> list[str]:
    """Those of the files that hold more than the kernel wrote, or that nobody can read."""
    found = []
    for name, theirs in ((settings.SETTINGS_REL, _settings_theirs), (IGNORES, _ignores_theirs), (OVERRIDES, _overrides_theirs)):
        try:
            if name in files and theirs(ctx):
                found.append(name)
        except (FactoryError, OSError, ValueError, AttributeError, KeyError, TypeError):
            found.append(name)
    return found


def uncommitted(ctx: Context) -> tuple[list[str], list[str], str]:
    """(the files with lines in no commit for which verify holds every change, those of them that hold a person's lines, what
    ends it for good)."""
    held = [name for name in waiting(ctx) if name in HELD]
    theirs = _not_setups(ctx, held)
    if theirs:
        return held, theirs, f"{' and '.join(theirs)} holds more than setup wrote, so the director commits it"
    where = " in the director's own session" if project.unattended(ctx) else ""
    return held, theirs, f"run factory setup --commit{where} (one local commit of setup's own files)"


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
    if own and has_commit(ctx):
        own, said = list(filter(_is_code, own)), "no commit holds the code of the project yet"
        if own and any(map(_is_code, _git(ctx, "ls-tree", "-r", "--name-only", "-z", "HEAD").stdout.split("\0"))):
            return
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
    if foreign := _not_setups(ctx, files):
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


def _link_target(ctx: Context, commit: str, name: str) -> bytes:
    """Compare Git objects behind a tracked link. Git never opens targets outside the tree."""
    result = subprocess.run(["git", "-C", str(ctx.project), "cat-file", "--batch-check=%(objectname)", "--follow-symlinks"],
                            input=os.fsencode(f"{commit}:./{name}\n"), capture_output=True)
    if result.returncode:
        raise FactoryError("git_failed", f"Could not compare the linked settings in {name}.")
    # An unchanged link can point at an untracked local file in both trees.
    if result.stdout.startswith(b"dangling ") or result.stdout.endswith(b" missing\n"):
        return b""
    return result.stdout


def changed_config(ctx: Context, commit: str, changed: list[str] | set[str]) -> list[str]:
    """Report the setting names only, including links whose tracked targets would change."""
    return [name for name in CHECKOUT_CONFIG if name in changed or (
        (ctx.project / name).is_symlink() and _link_target(ctx, "HEAD", name) != _link_target(ctx, commit, name))]


def keeps(ctx: Context, commit: str) -> None:
    """Refuse to move the checkout to a commit that lacks setup's files this one holds: the run would lose its checks and
    the session its settings, and verify would pass what the project's own lint refuses."""
    target = commit if commit.startswith("refs/heads/") else commit[:12]
    if missing := lost(ctx, commit):
        raise FactoryError("base_without_setup", f"{target} does not hold {', '.join(missing)}, which the commit checked "
                           "out here does, so a run that works there would lose the set-up. The checkout was not moved. Start "
                           "from a commit that holds them, or ask the director to merge the set-up into that branch")
    # A lane reads its live settings from the main checkout, regardless of its own branch.
    if not ctx.lane:
        changed = git_names(ctx.project, "diff", "--name-only", "--no-renames", "-z", "HEAD", commit, "--", *CHECKOUT_CONFIG)
        if affected := changed_config(ctx, commit, changed):
            head, destination = run_git(ctx.project, "rev-parse", "HEAD", f"{commit}^{{commit}}").splitlines()
            if commit.startswith("refs/heads/"):
                destination = f"{commit} ({destination})"
            raise FactoryError("base_config_changed", f"Switching from HEAD {head} to {destination} would change "
                               f"{', '.join(affected)}. The checkout was not moved. Keep the current branch and restrictions intact.")


def _pending(ctx: Context, held: list[str]) -> str:
    items = " and ".join(f"changes to {name}" if _tracked(ctx, name) else f"the new {name}" for name in held)
    return f"Until committed, {items} will trigger review on every run."


def require(ctx: Context) -> None:
    """Refuse a new run that could not finish, before anything of it is written."""
    _startable(ctx)
    if not has_commit(ctx):
        raise FactoryError("no_commit", "the project has no commit to start from. Run factory setup --commit, which makes "
                           "the first one from setup's own files, then factory begin again")
    held, theirs, way = uncommitted(ctx)
    if held and not (theirs and _tracked(ctx, INSTALLED)):  # a later change of the director's: verify holds it, and says so
        raise FactoryError("setup_uncommitted", f"{_pending(ctx, held)} First {way}, then factory begin again.")


def for_good(ctx: Context) -> str:
    """What the question of a change that verify holds adds, when it is held for lines that stay behind uncommitted."""
    held, _theirs, way = uncommitted(ctx)
    if not held:
        return ""
    return f" {_pending(ctx, held)} To resolve this once approved, {way}."


def beyond(ctx: Context, base: str, head: str) -> str:
    """Where a run starts that would start from base: head, when that adds nothing to it but setup's files. They were committed
    behind the work that passed, and the run would lose them."""
    ahead = _git(ctx, "merge-base", "--is-ancestor", base, head).returncode == 0
    return head if ahead and set(git_names(ctx.project, "diff", "--name-only", "--no-renames", "-z", base, head)) <= set(FILES) else base

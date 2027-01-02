"""The fair base: verify's base side, run in the project's own checkout (docs/ARCHITECTURE.md AD-9).

A worktree of base_sha is not a fair "before": it lacks ignored but required files
(node_modules, generated manifests, build output) and absolute environment paths still point
into the live checkout. So the base side runs here, in the project, with the change's files
temporarily put back to their content at a commit, and then restored.

Before the tree is touched, every path about to be reverted is copied, bytes and mode, into a
journal under the checkout's own .factory/cache/base-revert/ (git-ignored by setup; a lane keeps
its own even though it shares the main checkout's state), with a manifest written last. What the
window writes is noted there too. The restore runs in a finally block and stamps each restored
file with the current time, so a build tool that compares mtimes (cargo, make) rebuilds it rather
than keep a build of the window's content. SIGTERM and SIGHUP raise inside the window, so they
restore too.

A window that ran always puts the change back, since the checks that follow run on it. What it finds
in place of its own files, an edit that somebody saved in those seconds or what a test wrote there, it
first copies to a folder under .factory/cache/, and the watch (leftovers.py) names both.

SIGKILL cannot be caught: the journal stays on disk, and the next verify, freeze, land, repair or
profile prove recovers it. Somebody may have worked on by then. So after a kill a copy goes back only
where the tree still holds what the window wrote. Anything newer stays, its older copy is set aside
under .factory/cache/, and both are named. A journal is never written over: that would record the
reverted tree as the change.

A file that an earlier test run of the kernel left in the tree (untracked.py) is no part of the
base either. It is taken out for the window and goes back after it, whatever the base run left
in its place.

Files under .factory/ are never reverted. Test files, fixtures and test helpers stay unless the
caller asks for a clean base (keep_tests=False). The base side runs with
PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX, so it neither reads the change's
bytecode nor leaves its own behind.
"""

from __future__ import annotations

import errno
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path, PurePosixPath

from factory_cli import facts, status_line, untracked
from factory_cli.common import Context, FactoryError, shown

JOURNAL = Path("cache") / "base-revert"
MANIFEST = "manifest.json"
_OURS, _WROTE, _FOUND = "files", "wrote", "found"  # in the journal: what goes back, what the window writes, what it found instead
_SYMLINK = "120000"
_SHOWN = 5
_BESIDE_TESTS = {"__mocks__", "__snapshots__", "testdata"}  # folders of what the tests need, wherever they lie


class Interrupted(BaseException):
    """SIGTERM or SIGHUP inside the window or anywhere in verify: unwinds like Ctrl-C, so the restore runs."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"signal {signum}")
        self.signum = signum


# While the restore runs, a signal is held and raised once the tree is back.
_held: dict[str, int | bool] = {"restoring": False, "signal": 0}
kept: list[dict] = []  # the windows of this process that found something newer than their own files, for the watch to name (leftovers.py)


def testish(path: str, root: Path | None = None) -> bool:
    """A test file, fixture or test helper: it stays on the base side. Put back, a helper that the new test needs would make that
    test red for want of it, and earn a pass that nothing shows. Code in a folder called fixtures is product all the same, when
    no test folder holds it: a league has fixtures. So is a file in a folder that only sounds like a test folder (src/ab-test,
    app/testing, spec/) and does not say itself that it is a test (facts.test_folder, which reads it under root)."""
    where = PurePosixPath(path)
    folders = {part.lower() for part in where.parts[:-1]}
    return (facts.is_test(path, root) or where.name == "conftest.py" or facts.test_folder(path, root) or bool(folders & _BESIDE_TESTS)
            or "fixtures" in folders and where.suffix.lower() not in facts.CODE)


def _git(project: Path, *args: str, binary: bool = False, stdin: bytes | None = None) -> str | bytes:
    try:
        proc = subprocess.run(["git", "-C", str(project), *args], input=stdin, capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail}") from exc
    return proc.stdout if binary else proc.stdout.decode("utf-8", "surrogateescape")


def changed_paths(project: Path, sha: str) -> list[str]:
    """Paths whose working-tree state differs from sha: tracked edits and deletes less the kernel's own (status_line.py), plus
    the untracked files a change can contain (untracked.py). All are named from the project, also when it is a folder
    of the repository; what changed beside that folder is not listed."""
    tracked = _git(project, "diff", "--name-only", "--no-renames", "--relative", "-z", sha, "--").split("\0")
    paths = {path for path in tracked if path and not path.startswith(".factory/")}
    return sorted(paths.difference(status_line.marked(project, sha)) | set(untracked.split(project)[0]))


def plan(project: Path, sha: str, keep_tests: bool) -> list[str]:
    """The paths to put back to sha: every changed path, less tests when keep_tests, and less a package.json that brings
    the project's first test script: without it no test runs on the base side at all."""
    return [path for path in changed_paths(project, sha)
            if not (keep_tests and testish(path, project)) and not facts.first_test_script(project, path, sha)]


def journal_dir(ctx: Context) -> Path:
    """Per checkout, never shared: each lane reverts and restores only its own tree."""
    return ctx.local_state / JOURNAL


def _entries(sha: str, paths: list[str], project: Path, small: dict[str, tuple[str, int]] | None = None) -> dict[str, str]:
    """File and link modes at sha, in request order. A folder and its child can make Git list siblings too."""
    if not paths:
        return {}
    try:
        out = _git(project, "--literal-pathspecs", "ls-tree", "-zl" if small is not None else "-z", "--end-of-options", sha, "--", *paths)
    except OSError as exc:
        if exc.errno != errno.E2BIG or len(paths) == 1:
            raise
        mid = len(paths) // 2
        return _entries(sha, paths[:mid], project, small) | _entries(sha, paths[mid:], project, small)
    modes = {}
    for record in str(out).split("\0"):
        if not record:
            continue
        meta, name = record.split("\t", 1)
        mode, kind, oid, *size = meta.split()
        if kind == "blob":
            modes[name] = mode
            if small is not None and size and size[0].isdigit() and int(size[0]) <= 65536:
                small[name] = oid, int(size[0])
    return {path: modes[path] for path in paths if path in modes}


def _entry(sha: str, path: str, project: Path) -> str | None:
    return _entries(sha, [path], project).get(path)


def checked_out(project: Path, sha: str, path: str, mode: str) -> bytes:
    """The file at path in sha as a checkout writes it, ends of lines and filters applied: the raw blob is not what the
    project's tests read on the base branch. A link is its target."""
    how = "blob" if mode == _SYMLINK else "--filters"
    return bytes(_git(project, "cat-file", how, f"{sha}:./{path}", binary=True))


def _plain_bytes(project: Path, group: dict[str, tuple[str, int]]) -> dict[str, bytes]:
    """Up to 64 small blobs (4 MiB). Git can report raw lengths for filtered output, so only group
    paths with no attributes and no automatic conversion. Validate every frame before using any."""
    # GIT_CONFIG can redirect git config alone, leaving cat-file on the repository setting.
    if len(group) < 5 or "GIT_CONFIG" in os.environ:
        return {}
    try:
        if _git(project, "config", "--default=false", "--get", "core.autocrlf") != "false\n":
            return {}
        names = "".join(path + "\0" for path in group).encode("utf-8", "surrogateescape")
        fields = _git(project, "check-attr", "-a", "-z", "--stdin", stdin=names).split("\0")
        if fields.pop() or len(fields) % 3 or set(fields[::3]) - group.keys():
            return {}
        for path in fields[::3]:
            group.pop(path, None)
        if len(group) < 2:
            return {}
        request = "".join(oid + "\n" for oid, _ in group.values()).encode()
        stream = io.BytesIO(_git(project, "cat-file", "--batch", stdin=request, binary=True))
    except (FactoryError, OSError):
        return {}
    result = {}
    for path, (oid, size) in group.items():
        if stream.readline() != f"{oid} blob {size}\n".encode():
            return {}
        result[path] = stream.read(size)
        if stream.read(1) != b"\n":
            return {}
    return {} if stream.read(1) else result


def _is_file(path: Path) -> bool:
    return path.is_symlink() or path.is_file()


def _in_the_way(project: Path, path: str) -> str | None:
    """The file or link that stands where path has a folder: what lies behind a link is not in this tree."""
    above = [parent.as_posix() for parent in reversed(PurePosixPath(path).parents[:-1])]
    return next((parent for parent in above if _is_file(project / parent)), None)


def _present(project: Path, path: str) -> bool:
    """Whether the tree itself has a file or a link at path."""
    return _in_the_way(project, path) is None and _is_file(project / path)


def _blocked(project: Path, path: str) -> bool:
    """Whether no file can be put at path: a folder is there, or a file where its folder belongs."""
    target = project / path
    return _in_the_way(project, path) is not None or (target.is_dir() and not target.is_symlink())


def _obstacles(project: Path, path: str) -> list[str]:
    """What must go before a file can stand at path: the file in place of its folder, or the files of the folder in its
    own place. A repository of its own in there (a submodule) is never reverted, and so stays in the way."""
    above, target = _in_the_way(project, path), project / path
    if above is not None:
        return [above]
    if target.is_symlink() or not target.is_dir() or next(target.rglob(".git"), None) is not None:
        return []
    return [found.relative_to(project).as_posix() for found in target.rglob("*") if _is_file(found)]


def _prune(project: Path, folder: Path) -> None:
    """Remove folders the removal left empty, up to the project; the restore makes them again."""
    while folder != project and project in folder.parents:
        try:
            folder.rmdir()
        except OSError:
            return
        folder = folder.parent


def _copy(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.is_symlink():
        os.symlink(os.readlink(source), dest)
    else:
        shutil.copy2(source, dest)


def _put(source: Path, target: Path, folder: Path) -> None:
    """A copy of source at target, in one step: a kill never leaves half a file, nor none where both sides have one."""
    fresh = folder / "fresh"
    fresh.unlink(missing_ok=True)
    _copy(source, fresh)
    if not fresh.is_symlink():  # newer than any build of what was there (cargo, make)
        os.utime(fresh)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(fresh, target)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        target.unlink(missing_ok=True)  # another file system is mounted there
        _copy(fresh, target)


def note(folder: Path, path: str, data: bytes, mode: str = "100644", *, access: int | None = None) -> None:
    """Keep in the journal what the window writes at path: after a kill this, and nothing newer, may be taken back."""
    dest = folder / _WROTE / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if mode == _SYMLINK:
        os.symlink(data.decode("utf-8", "surrogateescape"), dest)
        return
    # Git records executability, not who may read a local file. A base check must not widen access.
    saved = folder / _OURS / path
    if access is None and _in_the_way(folder / _OURS, path) is None and not saved.is_symlink() and saved.is_file():
        local = saved.stat().st_mode
        access = (local | 0o100) if mode == "100755" else (local & 0o666)
    if access is not None:
        dest.touch(mode=0o600)
    dest.write_bytes(data)
    if access is None:
        access = dest.stat().st_mode & 0o644
        if mode == "100755":
            access |= (access & 0o444) >> 2
    os.chmod(dest, access & 0o777)


def note_applied(folder: Path, tree: Path, paths: list[str]) -> None:
    """Record what Git actually installed, including modes and link targets."""
    for path in paths:
        if _present(tree, path):
            _copy(tree / path, folder / _WROTE / path)


def _write_manifest(folder: Path, manifest: dict) -> None:
    tmp = folder / (MANIFEST + ".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, folder / MANIFEST)


def _alive(pid: object) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _drop(project: Path, made: list[str]) -> None:
    """Remove the folders that the window made, unless something is in them."""
    for folder in sorted(made, key=len, reverse=True):
        if _in_the_way(project, folder) is None:
            with suppress(OSError):
                (project / folder).rmdir()


def pending(ctx: Context) -> dict | None:
    """The journal a reverted tree left behind, or None."""
    path = journal_dir(ctx) / MANIFEST
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FactoryError("corrupt_state", f"{path} cannot be read: {exc}") from exc


def _where(project: Path) -> str:
    """The branch, and the merge in progress if there is one: copies taken on one belong to no other."""
    asked = (("branch", "--show-current"), ("rev-parse", "-q", "--verify", "MERGE_HEAD"))
    said = [subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True).stdout for args in asked]
    return " ".join(" ".join(said).split())


def _holds(project: Path, path: str, copies: Path) -> bool:
    """Compare the two trees without looking behind a link in either one."""
    current, saved = _present(project, path), _present(copies, path)
    if not current or not saved:
        return current == saved
    target, copy = project / path, copies / path
    if target.is_symlink() or copy.is_symlink():
        return target.is_symlink() and copy.is_symlink() and os.readlink(target) == os.readlink(copy)
    return not (target.stat().st_mode ^ copy.stat().st_mode) & 0o777 and target.read_bytes() == copy.read_bytes()


def _set_aside(ctx: Context, copies: Path, of: list[str]) -> str | None:
    """Take these copies out of the journal, which goes next; the folder they are in, or None when none is of such a path."""
    if not any(_present(copies, path) for path in of):
        return None
    aside = Path(tempfile.mkdtemp(prefix="set-aside-", dir=journal_dir(ctx).parent))
    os.replace(copies, aside)
    return shown(ctx, aside)


def _put_back(project: Path, folder: Path, manifest: dict, killed: bool) -> tuple[list[str], list[str], list[str]]:
    """(restored, kept, instead). After a kill a path goes back only where the tree still holds what the window wrote, on
    the same branch. A window that ran puts every path back, and first copies what it finds there instead. Whatever a run
    left where an earlier run's file was is nobody's work: that file goes back over it."""
    ours, here = folder / _OURS, manifest.get("where") in (None, _where(project))
    originals = {entry["path"] for entry in manifest["paths"] if entry["existed"] and _present(ours, entry["path"])}
    paths = [entry["path"] for entry in manifest["paths"] if not entry["existed"] or entry["path"] in originals]
    left = set(manifest.get("left") or [])
    restored: list[str] = []
    kept: list[str] = []
    instead: list[str] = []
    for path in paths:
        if _holds(project, path, ours):
            continue
        known = path in left or _holds(project, path, folder / _WROTE)
        (restored if here and (known or not killed) else kept).append(path)
        if here and not known and not killed and _present(project, path):
            _copy(project / path, folder / _FOUND / path)
            instead.append(path)
    for path in restored:
        if path not in originals and _present(project, path):
            (project / path).unlink()
    _drop(project, manifest["made_dirs"])
    for path in [path for path in restored if path in originals]:
        if _blocked(project, path):  # by something newer
            restored.remove(path)
            kept.append(path)
        else:
            _put(ours / path, project / path, folder)
    return restored, kept, instead


def _close(ctx: Context, folder: Path, manifest: dict, killed: bool) -> dict | None:
    """End a window. {ticket, restored, kept, aside, instead, saved, killed}: aside is the folder with the older copies of
    what was kept, saved the one with what stood in place of the change's files. None when nothing was to do."""
    restored, newer, instead = _put_back(ctx.project, folder, manifest, killed)
    aside, saved = _set_aside(ctx, folder / _OURS, newer), _set_aside(ctx, folder / _FOUND, instead)
    shutil.rmtree(folder, ignore_errors=True)
    if not restored and not newer:
        return None
    found = {"ticket": manifest.get("ticket"), "restored": restored, "kept": newer, "aside": aside, "instead": instead,
             "saved": saved, "killed": killed}
    if killed or newer or instead:
        sys.stderr.write(f"factory: {told(found)}\n")
    return found


def recover(ctx: Context) -> dict | None:
    """Put back what a run that died inside the window left reverted. Refuse while its owner lives."""
    folder = journal_dir(ctx)
    manifest = pending(ctx)
    if manifest is None:
        shutil.rmtree(folder, ignore_errors=True)  # a journal whose manifest never landed: tree untouched
        return None
    if manifest.get("pid") != os.getpid() and _alive(manifest.get("pid")):
        raise FactoryError(
            "base_revert_busy",
            f"process {manifest.get('pid')} has the project's change reverted for a base run; wait for it",
        )
    return _close(ctx, folder, manifest, killed=True)


def _named(paths: list[str]) -> str:
    return ", ".join(paths[:_SHOWN]) + (f" and {len(paths) - _SHOWN} more" if len(paths) > _SHOWN else "")


def told(found: dict) -> str:
    """What a restore did beyond putting the change back, in one line."""
    restored, newer, killed = len(found["restored"]), found["kept"], found.get("killed", True)
    said = [f"restored {restored} file{'s' * (restored != 1)} that a killed base run had left reverted"] if restored and killed else []
    if newer:
        said.append(f"kept {_named(newer)}, changed after a base run was killed" if killed else
                    f"could not put back {_named(newer)}, changed while a base run had the tree")
    if found.get("instead"):
        said.append(f"put back {_named(found['instead'])}, different after a base run: a test wrote there, or somebody saved "
                    f"an edit, which is kept in {found['saved']}")
    if found["aside"]:
        said.append(f"the copies from before that run are in {found['aside']}")
    return "; ".join(said)


def _snapshot(ctx: Context, ticket: str, sha: str, paths: list[str], left: set[str]) -> tuple[Path, dict]:
    folder = journal_dir(ctx)
    held = pending(ctx)
    if held is not None and held.get("pid") == os.getpid():
        raise FactoryError("base_revert_nested", "a base window is already open in this process")
    if folder.exists():
        recover(ctx)
    folder.mkdir(mode=0o700, parents=True)
    entries = [{"path": path, "existed": _present(ctx.project, path)} for path in paths]
    for path in (entry["path"] for entry in entries if entry["existed"]):
        _copy(ctx.project / path, folder / _OURS / path)
    parents = {parent for entry in entries if not entry["existed"] for parent in PurePosixPath(entry["path"]).parents}
    made = sorted(str(parent) for parent in parents if _in_the_way(ctx.project, str(parent)) is not None
                  or (ctx.project / parent).is_symlink() or not (ctx.project / parent).is_dir())
    manifest = {"schema": 1, "ticket": ticket, "sha": sha, "pid": os.getpid(), "where": _where(ctx.project), "paths": entries,
                "left": sorted(left), "made_dirs": made}
    _write_manifest(folder, manifest)
    return folder, manifest


def _apply(project: Path, base: dict[str, str], folder: Path, manifest: dict,
           small: dict[str, tuple[str, int]], retained: dict[str, str]) -> None:
    """The base's files in place of the change's. What the base lacks goes first, so that a folder can make room for a
    file or a link, and the other way round."""
    names = list(base)
    for i in range(0, len(names), 64):
        group = names[i:i + 64]
        plain = _plain_bytes(project, {p: small[p] for p in group if p in small})
        for path in group:
            data = plain[path] if path in plain else checked_out(project, manifest["sha"], path, base[path])
            note(folder, path, data, base[path])
    for path, text in retained.items():
        saved = folder / _OURS / path
        executable = saved.is_file() and saved.stat().st_mode & 0o100
        note(folder, path, text.encode("utf-8"), access=0o700 if executable else 0o600)
        base[path] = "100644"
    for path in (entry["path"] for entry in manifest["paths"] if entry["path"] not in base and entry["existed"]):
        (project / path).unlink()
        _prune(project, (project / path).parent)
    paths = [path for path in base if not _blocked(project, path)]  # a repository of its own stays
    parents = {parent for path in paths for parent in PurePosixPath(path).parents if not (project / parent).exists()}
    manifest["made_dirs"] = sorted(parent.as_posix() for parent in parents)
    _write_manifest(folder, manifest)
    for path in paths:
        _put(folder / _WROTE / path, project / path, folder)


@contextmanager
def base_view(project: Path, sha: str, files: frozenset[str]) -> Iterator[Path]:
    """A temporary folder with sha's files from each folder that holds one of files, read from git.

    failing_units reads the base's test files to tell "not on the base" apart. The fair base is the
    live checkout, back to the change by the time the outputs are compared, so it reads this
    view instead. Only the folders of the change's own files are written: nothing else is read.
    """
    tmp = Path(tempfile.mkdtemp(prefix="factory-base-view-"))
    try:
        for folder in sorted({PurePosixPath(path).parent.as_posix() for path in files}):
            spec = [] if folder == "." else ["--", f"{folder}/"]
            out = str(_git(project, "ls-tree", "-z", sha, *spec))
            for record in out.split("\0"):
                if not record:
                    continue
                meta, name = record.split("\t", 1)
                mode, kind, _obj = meta.split(" ")
                if kind != "blob" or mode == _SYMLINK:
                    continue
                dest = tmp / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(checked_out(project, sha, name, mode))
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _raise_interrupted(signum: int, _frame: object) -> None:
    if _held["restoring"]:
        _held["signal"] = signum
        return
    _interrupt(signum)


def _interrupt(signum: int) -> None:
    if signum == signal.SIGINT:
        raise KeyboardInterrupt
    raise Interrupted(signum)


@contextmanager
def signals() -> Iterator[None]:
    """SIGINT, SIGTERM and SIGHUP raise inside the block and wait out a restore. verify is one such block, and so is
    each window: without a handler the process dies at once, and the test run it started goes on alone.

Only the main thread can install handlers."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = {}
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        previous[sig] = signal.signal(sig, _raise_interrupted)
    try:
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def base_env(ctx: Context) -> dict[str, str]:
    """The base side's environment: no bytecode read from or written to the change's caches."""
    prefix = journal_dir(ctx) / "pycache"
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": str(prefix)}


@contextmanager
def reverted(ctx: Context, ticket: str, sha: str | None, paths: list[str], *,
             retained: dict[str, str] | None = None) -> Iterator[Path]:
    """Run against a commit or the current change. Restore retained review files in the same journal."""
    retained = retained or {}
    small: dict[str, tuple[str, int]] = {}
    base = _entries(sha, paths, ctx.project, small if len(paths) >= 5 else None) if sha else {}
    for name in retained:
        path = PurePosixPath(name)
        target = ctx.project / name
        if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
                or _blocked(ctx.project, name) or target.is_symlink() or (target.exists() and not target.is_file())
                or any(str(parent) in base for parent in path.parents)
                or any(p.startswith(name + "/") for p in base)):
            raise FactoryError("finding_path", f"Cannot replay the review file at {name}. Move the conflicting path and retry.")
        base.pop(name, None)
    obstacles = {more for path in base for more in _obstacles(ctx.project, path)}
    left = untracked.left_by_runs(ctx.project) if sha else set()
    with journaled(ctx, ticket, sha or "HEAD", sorted({*paths, *obstacles, *left, *retained}), left) as (folder, manifest):
        _apply(ctx.project, base, folder, manifest, small, retained)
        yield ctx.project


@contextmanager
def journaled(ctx: Context, owner: str, sha: str, paths: list[str], left: Iterable[str] = ()) -> Iterator[tuple[Path, dict]]:
    """A window in which the caller may rewrite paths in the checkout: journaled first, restored always.

    The restore runs on the way out, on SIGINT, SIGTERM and SIGHUP, and, after a SIGKILL, on the
    next verify, repair or profile prove. `reverted` and the planted mutants of `profile prove` use it.
    What it writes, the caller notes (note): after a kill, a path that holds anything else is somebody's newer work
    and stays. left names the paths that hold a file from an earlier run, which nobody works on.
    """
    with signals():
        folder, manifest = _snapshot(ctx, owner, sha, paths, set(left))
        try:
            yield folder, manifest
        finally:
            _held["restoring"], _held["signal"] = True, 0
            try:
                found = _close(ctx, folder, manifest, killed=False)
                if found and (found["kept"] or found["instead"]):
                    kept.append(found)
            finally:
                _held["restoring"] = False
            if _held["signal"]:
                _interrupt(_held["signal"])

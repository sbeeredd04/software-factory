"""The fair base: verify's base side, run in the project's own checkout (docs/ARCHITECTURE.md AD-9).

A worktree of base_sha is not a fair "before": it lacks ignored but required files
(node_modules, generated manifests, build output) and absolute environment paths still point
into the live checkout. So the base side runs here, in the project, with the change's files
temporarily put back to their content at a commit, and then restored.

Before the tree is touched, every path about to be reverted is copied, bytes and mode, into a
journal under the checkout's own .factory/cache/base-revert/ (git-ignored by setup; a lane keeps
its own even though it shares the main checkout's state), with a manifest written last.
The restore runs in a finally block and stamps each restored file with the current time, so a
build tool that compares mtimes (cargo, make) rebuilds it rather than keep a build of the window's
content. SIGTERM and SIGHUP raise inside the window, so they restore too. SIGKILL cannot be caught: the journal stays on disk, and the next `factory verify`
or `factory repair` restores it. A journal is never written over: that would record the
reverted tree as the change.

Files under .factory/ are never reverted. Test files, fixtures and test helpers stay unless the
caller asks for a clean base (keep_tests=False). The base side runs with
PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX, so it neither reads the change's
bytecode nor leaves its own behind.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from factory_cli import facts, untracked
from factory_cli.common import Context, FactoryError

JOURNAL = Path("cache") / "base-revert"
MANIFEST = "manifest.json"
_SUBMODULE = "160000"
_SYMLINK = "120000"
_TEST_FOLDERS = {"test", "tests", "__tests__", "__mocks__", "__snapshots__", "spec", "specs", "testing", "testdata"}


class Interrupted(BaseException):
    """SIGTERM or SIGHUP inside the window: unwinds like Ctrl-C, so the restore runs."""


# While the restore runs, a signal is held and raised once the tree is back.
_held: dict[str, int | bool] = {"restoring": False, "signal": 0}


def testish(path: str) -> bool:
    """A test file, fixture or test helper: it stays on the base side. Put back, a helper that the new test needs would make that
    test red for want of it, and earn a pass that nothing shows. Code in a folder called fixtures is product all the same, when
    no test folder holds it: a league has fixtures."""
    where = PurePosixPath(path)
    folders = {part.lower() for part in where.parts[:-1]}
    return (facts.is_test(path) or where.name == "conftest.py" or bool(folders & _TEST_FOLDERS)
            or "fixtures" in folders and where.suffix.lower() not in facts.CODE)


def _git(project: Path, *args: str, binary: bool = False) -> str | bytes:
    try:
        proc = subprocess.run(["git", "-C", str(project), *args], capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail}") from exc
    return proc.stdout if binary else proc.stdout.decode("utf-8", "surrogateescape")


def changed_paths(project: Path, sha: str) -> list[str]:
    """Paths whose working-tree state differs from sha: tracked edits and deletes, plus the untracked
    files a change can contain (untracked.py). All are named from the project, also when it is a folder
    of the repository; what changed beside that folder is not listed."""
    tracked = _git(project, "diff", "--name-only", "--no-renames", "--relative", "-z", sha, "--").split("\0")
    paths = {path for path in tracked if path and not path.startswith(".factory/")}
    return sorted(paths | set(untracked.split(project)[0]))


def plan(project: Path, sha: str, keep_tests: bool) -> list[str]:
    """The paths to put back to sha: every changed path, less tests when keep_tests."""
    return [path for path in changed_paths(project, sha) if not (keep_tests and testish(path))]


def journal_dir(ctx: Context) -> Path:
    """Per checkout, never shared: each lane reverts and restores only its own tree."""
    return ctx.local_state / JOURNAL


def _entry(sha: str, path: str, project: Path) -> tuple[str, str] | None:
    """(mode, object) of path at sha; None when sha has no such path."""
    out = _git(project, "ls-tree", "-z", sha, "--", path)
    for record in str(out).split("\0"):
        if not record:
            continue
        meta, name = record.split("\t", 1)
        if name == path:
            mode, _kind, obj = meta.split(" ")
            return mode, obj
    return None


def _remove(target: Path) -> None:
    if target.is_symlink() or target.is_file():
        target.unlink()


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


def _restore(project: Path, folder: Path, manifest: dict) -> None:
    files = folder / "files"
    for entry in manifest["paths"]:
        target = project / entry["path"]
        _remove(target)
        if entry["existed"]:
            _copy(files / entry["path"], target)
            if not target.is_symlink():  # newer than any build of the window's content (cargo, make)
                os.utime(target)
    for made in sorted(manifest.get("made_dirs", []), key=len, reverse=True):
        try:
            (project / made).rmdir()
        except OSError:
            pass  # not empty, or already gone


def pending(ctx: Context) -> dict | None:
    """The journal a reverted tree left behind, or None."""
    path = journal_dir(ctx) / MANIFEST
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FactoryError("corrupt_state", f"{path} cannot be read: {exc}") from exc


def recover(ctx: Context) -> dict | None:
    """Restore a journal left by a run that died inside the window. Refuse while its owner lives."""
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
    _restore(ctx.project, folder, manifest)
    shutil.rmtree(folder, ignore_errors=True)
    return {"ticket": manifest.get("ticket"), "restored": [entry["path"] for entry in manifest["paths"]]}


def _snapshot(ctx: Context, ticket: str, sha: str, paths: list[str]) -> tuple[Path, dict]:
    folder = journal_dir(ctx)
    held = pending(ctx)
    if held is not None and held.get("pid") == os.getpid():
        raise FactoryError("base_revert_nested", "a base window is already open in this process")
    if folder.exists():
        recover(ctx)
    files = folder / "files"
    files.mkdir(parents=True)
    entries = []
    for path in paths:
        source = ctx.project / path
        existed = source.is_symlink() or source.is_file()
        if existed:
            _copy(source, files / path)
        entries.append({"path": path, "existed": existed})
    manifest = {"schema": 1, "ticket": ticket, "sha": sha, "pid": os.getpid(), "paths": entries, "made_dirs": []}
    _write_manifest(folder, manifest)
    return folder, manifest


def _apply(ctx: Context, sha: str, folder: Path, manifest: dict) -> None:
    project = ctx.project
    for entry in manifest["paths"]:
        target = project / entry["path"]
        if target.is_dir() and not target.is_symlink():
            continue  # a directory (a submodule checkout) is never reverted
        found = _entry(sha, entry["path"], project)
        _remove(target)
        if found is None:
            _prune(project, target.parent)
            continue
        mode, obj = found
        if mode == _SUBMODULE:
            continue
        missing = [parent for parent in target.parents if parent != project and project in parent.parents and not parent.exists()]
        if missing:
            manifest["made_dirs"].extend(parent.relative_to(project).as_posix() for parent in missing)
            _write_manifest(folder, manifest)
            target.parent.mkdir(parents=True, exist_ok=True)
        data = _git(project, "cat-file", "blob", obj, binary=True)
        if mode == _SYMLINK:
            os.symlink(bytes(data).decode("utf-8", "surrogateescape"), target)
            continue
        target.write_bytes(bytes(data))
        os.chmod(target, 0o755 if mode == "100755" else 0o644)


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
                mode, kind, obj = meta.split(" ")
                if kind != "blob" or mode == _SYMLINK:
                    continue
                dest = tmp / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(bytes(_git(project, "cat-file", "blob", obj, binary=True)))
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
    raise Interrupted(f"signal {signum}")


@contextmanager
def _signals() -> Iterator[None]:
    """SIGINT, SIGTERM and SIGHUP raise inside the window and wait out the restore.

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
def reverted(ctx: Context, ticket: str, sha: str, paths: list[str]) -> Iterator[Path]:
    """The project with paths put back to their content at sha; restored on the way out, always."""
    with journaled(ctx, ticket, sha, paths) as (folder, manifest):
        _apply(ctx, sha, folder, manifest)
        yield ctx.project


@contextmanager
def journaled(ctx: Context, owner: str, sha: str, paths: list[str]) -> Iterator[tuple[Path, dict]]:
    """A window in which the caller may rewrite paths in the checkout: journaled first, restored always.

    The restore runs on the way out, on SIGINT, SIGTERM and SIGHUP, and, after a SIGKILL, on the
    next verify, repair or profile prove. `reverted` and the planted mutants of `profile prove` use it.
    """
    with _signals():
        folder, manifest = _snapshot(ctx, owner, sha, paths)
        try:
            yield folder, manifest
        finally:
            _held["restoring"], _held["signal"] = True, 0
            try:
                _restore(ctx.project, folder, manifest)
                shutil.rmtree(folder, ignore_errors=True)
            finally:
                _held["restoring"] = False
            if _held["signal"]:
                _interrupt(_held["signal"])

"""What the kernel's own test runs leave in the tree is not the change (docs/ARCHITECTURE.md AD-9).

The kernel runs the project's tests in the checkout itself: in verify, in the trial run of freeze, and on the merged
tree when a lane lands. A test that is stopped cannot put a tracked file back, and a test that writes a report makes
a file that nobody ignored. The pass was bound to both: without them seal found another patch, and with them a lane
could not land until the agent committed the gate's own output.

So every such run happens under one watch. It notes the tree before the first run and compares after the last. The
note is a tree object written through a throwaway index, so the real index is never touched. A file that is different
after the runs is put back as it was. The kernel cannot tell what a test wrote from an edit that somebody saved in
the meantime, so the other version is kept as a file under .factory/cache/ and the evidence says where. A file that is
new stays where it is, and untracked.py keeps it out of every patch while git does not track it. A base window
(fair_base.py) follows the same rule at its own end. Where it could not put the change back, the checks after it did
not run on the change, and that earns a fail.
"""

from __future__ import annotations

import errno
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from factory_cli import binding, facts, fair_base, untracked
from factory_cli.common import Context, FactoryError, shown
from factory_cli.verify_shell import item

CHECK, NEWER, BACK = "own-runs", "base-revert", "put back "
KEPT = Path("cache") / "own-runs"
_SHOWN = 5


def _tree(project: Path, less: Sequence[str] = ()) -> str:
    """The working tree outside .factory/, untracked files included but those that less names, as a tree object."""
    holder = Path(tempfile.mkdtemp(prefix="factory-tree-"))
    env = {**os.environ, "GIT_INDEX_FILE": str(holder / "index")}
    born = subprocess.run(["git", "-C", str(project), "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode == 0
    try:
        if born:  # else no commit yet, as in a project that begins empty: every file is new
            binding._git(project, "read-tree", "HEAD", env=env)
        untracked.stage(project, env, edits=born, less=less)
        return binding._git(project, "write-tree", env=env).decode("ascii").strip()
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise FactoryError("git_failed", f"git cannot stage the working tree: {detail}") from exc
    finally:
        shutil.rmtree(holder, ignore_errors=True)


def _access(project: Path, name: str) -> int | None:
    try:
        mode = os.lstat(os.path.join(project, name)).st_mode
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP) or (
            isinstance(exc, PermissionError) and fair_base._in_the_way(project, name)
        ):
            return None
        raise
    return mode & 0o777 if stat.S_ISREG(mode) else None


def _permissions(project: Path, tree: str) -> dict[str, int]:
    """Git remembers executability, but two private files need not grant the same access."""
    names = binding._git(project, "ls-tree", "-rz", "--name-only", tree)
    return {name: bits for name in os.fsdecode(names).split("\0")
            if name and not name.startswith(".factory/") and (bits := _access(project, name)) is not None}


def _put(project: Path, tree: str, path: str, access: int | None) -> bool:
    """The file at path as tree has it, or none when tree has none. False when something else stands there now, which
    is left alone."""
    mode, target = fair_base._entry(tree, path, project), project / path
    if fair_base._in_the_way(project, path) or (not target.is_symlink() and target.is_dir()):
        return False
    data = fair_base.checked_out(project, tree, path, mode) if mode else b""
    if mode is None:
        target.unlink(missing_ok=True)
        return True
    target.parent.mkdir(parents=True, exist_ok=True)
    if mode == fair_base._SYMLINK:
        target.unlink(missing_ok=True)
        os.symlink(data.decode("utf-8", "surrogateescape"), target)
    else:
        if access is None:
            return False
        fd, fresh = tempfile.mkstemp(dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(data)
            os.chmod(fresh, access)
            os.replace(fresh, target)
        finally:
            Path(fresh).unlink(missing_ok=True)
    return True


def _keep(ctx: Context, after: str, paths: list[str]) -> str | None:
    """A copy of each file as the runs left it. The folder is named for what it holds, so a test that writes the same
    at every run fills one folder, and an edit gets one of its own."""
    paths = [path for path in paths if fair_base._present(ctx.project, path)]
    if not paths:
        return None
    held = binding._git(ctx.project, "ls-tree", "-r", after, "--", *paths)
    folder = ctx.local_state / KEPT / hashlib.sha256(held).hexdigest()[:12]
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for path in paths:
        (folder / path).unlink(missing_ok=True)
        fair_base._copy(ctx.project / path, folder / path)
    return shown(ctx, folder)


def _named(paths: set[str]) -> str:
    more = f" and {len(paths) - _SHOWN} more" if len(paths) > _SHOWN else ""
    return ", ".join(sorted(paths)[:_SHOWN]) + more


def _changed_access(project: Path, access: dict[str, int]) -> set[str]:
    """A command can even remove the owner's read bit. Let Git read that file before comparing bytes."""
    changed = set()
    for name, old in access.items():
        current = _access(project, name)
        if current == old:
            continue
        changed.add(name)
        if current is None or fair_base._in_the_way(project, name):
            continue
        target = project / name
        if old & 0o400 and not current & 0o400 and target.lstat().st_nlink == 1:
            os.chmod(target, current | 0o400, follow_symlinks=False)
    return changed


def _content_changes(project: Path, before: str, after: str) -> set[str]:
    """Skip mode-only changes. Checking a blob out again can normalize line endings or lose a local status line."""
    raw = binding._git(project, "diff-tree", "-r", "--no-renames", "--relative", "--no-abbrev", "--raw", "-z", before, after)
    fields = iter(os.fsdecode(raw).split("\0"))
    changed = set()
    for header, path in zip(fields, fields):
        _, _, left, right, status = header.split()
        if left != right or status != "M":
            changed.add(path)
    return changed


def _tests(project: Path, paths: set[str]) -> set[str]:
    """Recognize a test on either side of a restore without reading through a link."""
    def local(path: str) -> bool:
        return fair_base._present(project, path) and not (project / path).is_symlink()

    return {path for path in paths if facts.is_test(path, project if local(path) else None)}


def _settle(ctx: Context, before: str, less: Sequence[str], access: dict[str, int]) -> list[dict]:
    """Put back what is different after the runs, and say what they left: at every watch, since each pass is read alone."""
    project = ctx.project
    modes = _changed_access(project, access)
    after = _tree(project, less)
    newer, fair_base.kept[:] = list(fair_base.kept), []
    changed = _content_changes(project, before, after)
    where = _keep(ctx, after, sorted(changed))
    tests = _tests(project, changed)
    back = {path for path in changed if _put(project, before, path, access.get(path))}
    restored_tests = back & (tests | _tests(project, back))
    for path in modes - changed:
        target = project / path
        if fair_base._in_the_way(project, path) or _access(project, path) is None:
            continue
        if target.lstat().st_nlink == 1:
            os.chmod(target, access[path], follow_symlinks=False)
            back.add(path)
    changed.update(modes)
    left = untracked.noted(project)
    found = [item(NEWER, "", "fail", f"{fair_base.told(one)}; the checks after that did not run on the change, so run this again")
             if one["kept"] else item(NEWER, "", "skipped", fair_base.told(one)) for one in newer]
    if changed - back:
        found.append(item(CHECK, "", "error", f"could not put back {_named(changed - back)}, different after the runs of this "
                          "gate; put it back by hand and run this again"))
    said = []
    if back:
        whose = f": a test wrote there, or somebody saved an edit, which is kept in {where}" if where else ""
        said.append(f"{BACK}{_named(back)}, different after the runs of this gate{whose}")
    if left:
        said.append(f"{_named(left)} was not in the tree before a run of this gate and is no part of the change: name it in "
                    ".gitignore when a test made it, or git add it when it belongs to the change")
    if restored_tests:
        said.append(f"test content changed during checks in {_named(restored_tests)}. "
                    "Keep those tests stable and rerun against the restored files")
    return found + ([item(CHECK, "", "fail" if restored_tests else "skipped", "; ".join(said))] if said else [])


def written_over(evidence: list[dict]) -> bool:
    """Whether the runs of a gate wrote over files that were there, which it then put back."""
    return any(one["check"] in (CHECK, NEWER) and BACK in one["detail"] for one in evidence)


def make_room(ctx: Context, sha: str) -> None:
    """Move away the files of earlier runs that lie where sha has a file: git writes no merge over a file it does not
    track, and the kernel's own leftover must not stop a lane that took the advice to git add the file."""
    names = sorted(name for name in untracked.left_by_runs(ctx.project) if fair_base._entry(sha, name, ctx.project))
    if not names:
        return
    (ctx.local_state / KEPT).mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="replaced-", dir=ctx.local_state / KEPT))
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(ctx.project / name, folder / name)
    sys.stderr.write(f"factory: moved {_named(set(names))}, left in {ctx.project} by an earlier test run, to {shown(ctx, folder)}: "
                     "the merge brings a file of that name\n")


@contextmanager
def watched(ctx: Context, evidence: list[dict], less: Sequence[str] = ()) -> Iterator[None]:
    """The block runs the kernel's commands. On the way out, also after an interrupt, the tree is the change again.
    Inside another watch of the same checkout this one does nothing: the outer one answers for both. less names untracked files
    that are none of its business, such as the test another reviewer has just put there or taken away."""
    if not untracked.watch(ctx.project):
        yield
        return
    try:
        before = _tree(ctx.project, less)
        access = _permissions(ctx.project, before)
        try:
            yield
        finally:
            evidence.extend(_settle(ctx, before, less, access))
    finally:
        untracked.end_watch(ctx.project)


@contextmanager
def quietly(ctx: Context, less: Sequence[str] = ()) -> Iterator[None]:
    """The watch for a command that writes no verdict (freeze, regress, finding add, review, profile prove): what it has to
    say goes to stderr, and a tree that is not back, or was not the change all the time, is an error."""
    found: list[dict] = []
    with watched(ctx, found, less):
        yield
    wrong = [one["detail"] for one in found if one["result"] != "skipped"]
    if wrong:
        raise FactoryError("tree_changed", "; ".join(wrong))
    sys.stderr.writelines(f"factory: {one['detail']}\n" for one in found)

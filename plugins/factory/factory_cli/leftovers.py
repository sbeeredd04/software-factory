"""What verify's own runs leave in the tree is not the change (docs/ARCHITECTURE.md AD-9).

The gate runs the project's tests in the checkout itself. A test that is stopped cannot put a tracked file back,
and a test that writes a report makes a file that nobody ignored. The pass was bound to both: without them seal
found another patch, and with them a lane could not land until the agent committed the gate's own output.

So verify notes the tree before its first run and compares after its last. The note is a tree object written
through a throwaway index, so the real index is never touched. A file of the change that a run changed or removed
is put back as it was. A file that a run made stays where it is, and untracked.py keeps it out of every patch
while git does not track it. The evidence names both.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from factory_cli import binding, fair_base, untracked
from factory_cli.common import Context, FactoryError
from factory_cli.verify_shell import item

CHECK, NEWER = "own-runs", "base-revert"
_SHOWN = 5


def _tree(project: Path) -> str:
    """The working tree outside .factory/, untracked files included, as a tree object."""
    holder = Path(tempfile.mkdtemp(prefix="factory-tree-"))
    env = {**os.environ, "GIT_INDEX_FILE": str(holder / "index")}
    try:
        binding._git(project, "read-tree", "HEAD", env=env)
        untracked.stage(project, env)
        return binding._git(project, "write-tree", env=env).decode("ascii").strip()
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise FactoryError("git_failed", f"git cannot stage the working tree: {detail}") from exc
    finally:
        shutil.rmtree(holder, ignore_errors=True)


def _put(project: Path, tree: str, path: str) -> bool:
    """The file at path as tree has it. False when something else stands there now, which is left alone."""
    mode, target = fair_base._entry(tree, path, project), project / path
    if mode is None or (target.is_dir() and not target.is_symlink()) or fair_base._in_the_way(project, path):
        return False
    data = fair_base.checked_out(project, tree, path, mode)
    target.unlink(missing_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    if mode == fair_base._SYMLINK:
        os.symlink(data.decode("utf-8", "surrogateescape"), target)
    else:
        target.write_bytes(data)
        os.chmod(target, 0o755 if mode == "100755" else 0o644)
    return True


def _named(paths: list[str]) -> str:
    more = f" and {len(paths) - _SHOWN} more" if len(paths) > _SHOWN else ""
    return ", ".join(paths[:_SHOWN]) + more


def _settle(ctx: Context, before: str) -> list[dict]:
    """Put back what the runs changed, and say what they left: at every verify, since each pass is read alone."""
    project, after = ctx.project, _tree(ctx.project)
    newer, fair_base.kept[:] = list(fair_base.kept), []
    stays = {path for one in newer for path in one["kept"]}  # work from during a base run: not the runs', so not put back
    listed = binding._git(project, "diff-tree", "-r", "--no-renames", "--relative", "-z", "--name-status", before, after)
    fields = listed.decode("utf-8", "surrogateescape").split("\0")
    gone = {path for status, path in zip(fields[0::2], fields[1::2]) if status == "A"} - stays
    changed = {path for status, path in zip(fields[0::2], fields[1::2]) if status != "A"} - stays
    for path in gone:  # tracked, and gone before the first run: the change removes it
        (project / path).unlink(missing_ok=True)
    back = {path for path in changed if _put(project, before, path)}
    stay = untracked.noted(project)
    found = [item(NEWER, "", "fail", f"{fair_base.told(one)}; a test that writes there must write elsewhere, and any other "
                  "work was not checked: verify again") for one in newer]
    if changed - back:
        found.append(item(CHECK, "", "error", f"could not put back {_named(sorted(changed - back))}, which a run of this gate "
                          "changed; put it back by hand and verify again"))
    said = [f"put back {_named(sorted(back | gone))}, which a run of this gate had changed; as the run left it: "
            f"git show {after[:12]}:<path>"] if back | gone else []
    if stay:
        said.append(f"{_named(sorted(stay))} is from a run of this gate and no part of the change; name it in .gitignore, "
                    "or git add it when it belongs to the change")
    return found + ([item(CHECK, "", "skipped", "; ".join(said))] if said else [])


@contextmanager
def watched(ctx: Context, evidence: list[dict]) -> Iterator[None]:
    """The block runs the gate's commands. On the way out, also after an interrupt, the tree is the change again."""
    untracked.watch(ctx.project)
    before = _tree(ctx.project)
    try:
        yield
    finally:
        evidence.extend(_settle(ctx, before))

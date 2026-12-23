"""Where `profile prove` runs: the checkout when it holds HEAD, else a scratch worktree (pending director sign-off).

In the checkout, an editable install of a src layout imports the code being mutated, and ignored
generated files (a _version.py) are present; a scratch worktree has only tracked files and its
imports can resolve to the checkout instead (H45). A dirty checkout is never proven in place.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from factory_cli import fair_base
from factory_cli.common import Context, FactoryError, folder

DEP_DIRS = ("node_modules", ".venv", "venv")


def _git(project: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail.strip()}") from exc


class Scratch:
    """The project in a detached worktree of HEAD outside it, removed and pruned on exit."""

    def __init__(self, project: Path) -> None:
        self.project = project
        self.holder = Path(tempfile.mkdtemp(prefix="factory-prove-"))
        self.tree = self.holder / "tree"

    def __enter__(self) -> Path:
        try:
            _git(self.project, "rev-parse", "--verify", "HEAD")
            _git(self.project, "worktree", "add", "--detach", "--quiet", str(self.tree), "HEAD")
        except FactoryError as exc:
            shutil.rmtree(self.holder, ignore_errors=True)
            raise FactoryError("no_commit", f"cannot open a scratch worktree of HEAD; commit first ({exc.message})") from exc
        place = self.tree / folder(self.project)
        place.mkdir(parents=True, exist_ok=True)  # HEAD may lack the folder
        for name in DEP_DIRS:  # ignored dependency folders the scratch tree would lack
            source = self.project / name
            if source.is_dir() and not (place / name).exists():
                (place / name).symlink_to(source, target_is_directory=True)
        return place

    def __exit__(self, *exc: object) -> None:
        removed = subprocess.run(["git", "-C", str(self.project), "worktree", "remove", "--force", str(self.tree)],
                                 capture_output=True, check=False)
        shutil.rmtree(self.holder, ignore_errors=True)
        if removed.returncode != 0:  # only then is our entry left behind; prune drops it
            subprocess.run(["git", "-C", str(self.project), "worktree", "prune"], capture_output=True, check=False)


_FOOTPRINT = (".factory", ".claude")  # what factory setup itself writes


def _footprint(path: str) -> bool:
    """Setup's own files, dependency folders and install or cache output: never part of the change."""
    parts = path.split("/")
    return (parts[0] in _FOOTPRINT or parts[0] in DEP_DIRS
            or any(part == "__pycache__" or part.endswith(".egg-info") for part in parts[:-1]))


def _clean(project: Path) -> bool:
    """The checkout holds HEAD: no edit or untracked file outside setup's footprint and install output."""
    try:
        _git(project, "rev-parse", "--verify", "HEAD")
        return all(_footprint(path) for path in fair_base.changed_paths(project, "HEAD"))
    except FactoryError:
        return False


@contextmanager
def tree_for(ctx: Context) -> Iterator[tuple[Path, str]]:
    """(where the commands run, "checkout" or "scratch")."""
    if _clean(ctx.project):
        yield ctx.project, "checkout"
        return
    with Scratch(ctx.project) as tree:
        yield tree, "scratch"

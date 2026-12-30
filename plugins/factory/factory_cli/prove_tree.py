"""Where `profile prove` and the smoke of `preflight` run what tests a commit: the checkout when it holds that commit and
nothing else, else a scratch worktree (pending director sign-off).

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
from factory_cli.common import Context, FactoryError, changes, folder

DEP_DIRS = ("node_modules", ".venv", "venv")


def _git(project: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail.strip()}") from exc


class Scratch:
    """The project in a detached worktree of a commit outside it, removed and pruned on exit. linked: the ignored folders of the
    checkout that it gets a link to."""

    def __init__(self, project: Path, sha: str = "HEAD", linked: tuple[str, ...] = DEP_DIRS) -> None:
        self.project, self.sha, self.linked = project, sha, linked
        self.holder = Path(tempfile.mkdtemp(prefix="factory-prove-"))
        self.tree = self.holder / "tree"

    def __enter__(self) -> Path:
        try:
            _git(self.project, "rev-parse", "--verify", self.sha)
            _git(self.project, "worktree", "add", "--detach", "--quiet", str(self.tree), self.sha)
        except FactoryError as exc:
            shutil.rmtree(self.holder, ignore_errors=True)
            raise FactoryError("no_commit", f"cannot open a scratch worktree of {self.sha[:12]}; commit first ({exc.message})") from exc
        place = self.tree / folder(self.project)
        place.mkdir(parents=True, exist_ok=True)  # the commit may lack the folder
        for name in self.linked:  # ignored dependency folders the scratch tree would lack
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


def _holds(project: Path, sha: str) -> bool:
    """The checkout stands at sha, with no edit in the whole repository."""
    return (_clean(project) and _git(project, "rev-parse", "HEAD").strip() == sha
            and not any(name.startswith("../") for _state, name in changes(project)))


@contextmanager
def tree_of(ctx: Context, sha: str) -> Iterator[tuple[Path, str]]:
    """tree_for() for any commit. The scratch worktree gets no link: what an editable install in a linked folder imports is the
    checkout, so a red commit could look green."""
    if _holds(ctx.project, sha):
        yield ctx.project, "checkout"
        return
    with Scratch(ctx.project, sha, ()) as tree:
        yield tree, "scratch"

"""Untracked files, split into those a change can contain and those git cannot add.

A checkout can hold untracked paths no commit can take: a dotfile Claude Code's Linux sandbox masks
(a device, or a file this user cannot read), a socket, a nested repository. One of them makes
`git add -A` fail as a whole, so every reader of "the change plus its untracked files" lists them
here and works on the usable ones. A file that came with one of the kernel's own test runs is in
neither list: from the moment it is there, since the base side of the next command must not hold it. Nor is Python's bytecode:
every run writes it anew, so in a project that does not ignore it a reviewer's test alone would change the patch (H104).
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
from collections.abc import Sequence
from pathlib import Path

from factory_cli import facts, status_line
from factory_cli.common import STATE_DIR, write_json

LEFT = Path(STATE_DIR) / "cache" / "left-by-runs.json"  # per checkout, as untracked files are
# What tests, installs and builds leave where no .gitignore names it. Only the Stop hook goes by these names, to tell the
# agent's first edit: a file under one of them can be the agent's own, so no gate may leave it out.
_MADE = ("__pycache__/**", "*.py[co]", ".*cache/**", "node_modules/**", "coverage/**", "htmlcov/**", ".nyc_output/**", ".tox/**",
         ".venv/**", "venv/**", "target/**", "*.egg-info/**", "test-results/**", "playwright-report/**", ".coverage*", "coverage.xml",
         "coverage.json", "coverage.out", "lcov.info", "*junit*.xml", ".DS_Store")
NOT_MADE = [f":(exclude,glob)**/{name}" for name in _MADE]
_BYTECODE = ":(exclude,glob)**/__pycache__/*.py[co]"
_before: dict[Path, set[str]] = {}  # under a watch (leftovers.py): the untracked files from before its first run


def _addable(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except OSError:
        return False
    return stat.S_ISLNK(mode) or (stat.S_ISREG(mode) and os.access(path, os.R_OK))


def tests(project: Path) -> dict[str, str]:
    """The untracked test files, each with a digest of what it holds now. A run notes them when it begins (runs.create): one
    that holds the same at verify lay there before the run, and is no test of its change."""
    return {name: facts.sha256(project / name) for name in split(project)[0] if facts.is_test(name, project)}


def _listed(project: Path, env: dict[str, str] | None = None, less: Sequence[str] = ()) -> set[str]:
    """Every untracked, non-ignored path outside .factory/ that is no bytecode, named from the project. env can name another index,
    less more pathspecs."""
    proc = subprocess.run(
        ["git", "-C", str(project), "ls-files", "--others", "--exclude-standard", "-z", "--", ".", ":(exclude).factory", _BYTECODE, *less],
        capture_output=True, env=env, check=True,
    )
    return {name for name in proc.stdout.decode("utf-8", "surrogateescape").split("\0") if name}


def _noted(project: Path) -> set[str]:
    try:
        return set(json.loads((project / LEFT).read_text(encoding="utf-8"))["files"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def left_by_runs(project: Path, *, listed: set[str] | None = None) -> set[str]:
    """The files that came with a test run of the kernel's own in this checkout, as long as git does not track them:
    those an earlier watch noted, and those new since the open one began. They are part of no change: git add makes
    one of them the agent's, .gitignore makes it nobody's."""
    earlier, before = _noted(project), _before.get(project)
    if not earlier and before is None:
        return set()
    now = _listed(project) if listed is None else listed
    return now & earlier | (now - before if before is not None else set())


def watch(project: Path) -> bool:
    """From here on a new untracked file in this checkout is a run's, until noted(). False when a watch is open
    there already: that one covers this one too."""
    if project in _before:
        return False
    _before[project] = _listed(project)
    return True


def end_watch(project: Path) -> None:
    """Drop this checkout's transient inventory even if Git could not take the final snapshot."""
    _before.pop(project, None)


def noted(project: Path) -> set[str]:
    """End the watch: what the runs left, written down for the commands to come."""
    left = left_by_runs(project)
    end_watch(project)
    if left or (project / LEFT).is_file():
        write_json(project / LEFT, {"schema": 1, "files": sorted(left)})
    return left


def split(project: Path, env: dict[str, str] | None = None, less: Sequence[str] = ()) -> tuple[list[str], list[str]]:
    """(usable, left_out): the listed paths, less those of the kernel's own runs, by whether git can add them."""
    names = _listed(project, env, less)
    # Only the unfiltered checkout listing describes what the watch can exclude.
    current = names if env is None and not less else None
    names = sorted(names - left_by_runs(project, listed=current) if names else names)
    # A nested repository is listed as its folder, with a trailing slash.
    usable = [name for name in names if not name.endswith("/") and _addable(project / name)]
    return usable, sorted(set(names) - set(usable))


def stage(project: Path, env: dict[str, str] | None = None, edits: bool = True, less: Sequence[str] = ()) -> list[str]:
    """Stage every edit, deletion and usable untracked file outside .factory/, less the queue's status lines and the untracked files
    that less names; return what was left out. An index that holds nothing has no edits to stage, and git refuses to look for them."""
    if edits:
        subprocess.run(["git", "-C", str(project), "add", "-u", "--", ".", ":(exclude).factory", *status_line.less(project, "HEAD")],
                       capture_output=True, env=env, check=True)
    usable, left_out = split(project, env, [f":(exclude,literal){name}" for name in less])
    if usable:
        subprocess.run(["git", "-C", str(project), "update-index", "--add", "--remove", "-z", "--stdin"],
                       input="\0".join(usable).encode("utf-8", "surrogateescape"), capture_output=True, env=env, check=True)
    return left_out

"""Untracked files, split into those a change can contain and those git cannot add.

A checkout can hold untracked paths no commit can take: a dotfile Claude Code's Linux sandbox masks
(a device, or a file this user cannot read), a socket, a nested repository. One of them makes
`git add -A` fail as a whole, so every reader of "the change plus its untracked files" lists them
here and works on the usable ones. A file that one of verify's own runs made is in neither list.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
from collections.abc import Sequence
from pathlib import Path

from factory_cli import facts
from factory_cli.common import STATE_DIR, write_json

LEFT = Path(STATE_DIR) / "cache" / "left-by-runs.json"  # per checkout, as untracked files are
# What tests, installs and builds leave where no .gitignore names it. Only the Stop hook goes by these names, to tell the
# agent's first edit: a file under one of them can be the agent's own, so no gate may leave it out.
_MADE = ("__pycache__/**", "*.py[co]", ".*cache/**", "node_modules/**", "coverage/**", "htmlcov/**", ".nyc_output/**", ".tox/**",
         ".venv/**", "venv/**", "target/**", "*.egg-info/**", "test-results/**", "playwright-report/**", ".coverage*", "coverage.xml",
         "coverage.json", "coverage.out", "lcov.info", "*junit*.xml", ".DS_Store")
NOT_MADE = [f":(exclude,glob)**/{name}" for name in _MADE]


def _addable(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except OSError:
        return False
    return stat.S_ISLNK(mode) or (stat.S_ISREG(mode) and os.access(path, os.R_OK))


def left_by_runs(project: Path) -> set[str]:
    """The files that a run of verify's own made in this checkout (leftovers.py), as long as git does not track them.
    They are part of no change: git add makes one of them the agent's, .gitignore makes it nobody's."""
    try:
        names = json.loads((project / LEFT).read_text(encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return set()
    if not names:
        return set()
    proc = subprocess.run(["git", "--literal-pathspecs", "-C", str(project), "ls-files", "--others", "--exclude-standard", "-z",
                           "--", *names], capture_output=True, check=True)
    return {name for name in proc.stdout.decode("utf-8", "surrogateescape").split("\0") if name}


def leave(project: Path, names: list[str]) -> None:
    """Note files that a run of verify's own made."""
    write_json(project / LEFT, {"schema": 1, "files": sorted(left_by_runs(project) | set(names))})


def tests(project: Path) -> dict[str, str]:
    """The untracked test files, each with a digest of what it holds now. A run notes them when it begins (runs.create): one
    that holds the same at verify lay there before the run, and is no test of its change."""
    return {name: facts.sha256(project / name) for name in split(project)[0] if facts.is_test(name, project)}


def outside(project: Path) -> set[str]:
    """The untracked paths that are in no patch: those git cannot add, and those a run of verify's own made."""
    return set(split(project)[1]) | left_by_runs(project)


def split(project: Path, env: dict[str, str] | None = None, less: Sequence[str] = ()) -> tuple[list[str], list[str]]:
    """(usable, left_out): untracked, non-ignored paths outside .factory/. env can name another index, less more pathspecs."""
    proc = subprocess.run(
        ["git", "-C", str(project), "ls-files", "--others", "--exclude-standard", "-z", "--", ".", ":(exclude).factory", *less],
        capture_output=True, env=env, check=True,
    )
    names = {name for name in proc.stdout.decode("utf-8", "surrogateescape").split("\0") if name}
    names = sorted(names - left_by_runs(project) if names else names)
    # A nested repository is listed as its folder, with a trailing slash.
    usable = [name for name in names if not name.endswith("/") and _addable(project / name)]
    return usable, sorted(set(names) - set(usable))


def stage(project: Path, env: dict[str, str] | None = None) -> list[str]:
    """Stage every edit, deletion and usable untracked file outside .factory/; return what was left out."""
    subprocess.run(["git", "-C", str(project), "add", "-u", "--", ".", ":(exclude).factory"],
                   capture_output=True, env=env, check=True)
    usable, left_out = split(project, env)
    if usable:
        subprocess.run(["git", "-C", str(project), "update-index", "--add", "--remove", "-z", "--stdin"],
                       input="\0".join(usable).encode("utf-8", "surrogateescape"), capture_output=True, env=env, check=True)
    return left_out

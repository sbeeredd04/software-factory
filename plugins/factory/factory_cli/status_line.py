"""The status line that `factory queue` writes into a backlog file, with the director's grant, is nobody's change (AD-10).

The kernel notes each file it wrote one into, per checkout. As long as such a file is what the kernel makes of the older
version, to the letter, it is left out wherever a change is read: the tier, the patch a pass is bound to, what seal and begin
call uncommitted. A change of anything else in it is somebody's, and then all of the file counts.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from factory_cli.common import STATE_DIR, FactoryError, atomic_write, write_json

STATES = (
    "open", "claimed", "in progress", "pr open", "merge-ready", "merged to integration",
    "needs-human", "duplicate", "out of scope", "parked",
)
LINE = re.compile(r"^status[ \t]*:.*$")
NOTED = Path(STATE_DIR) / "cache" / "status-lines.json"  # per checkout, as the edits are
_FENCE = "---"


def _find(lines: list[str]) -> tuple[int | None, int | None]:
    """(the status line, the end) of the frontmatter that opens the lines; None for what is not there."""
    if not lines or lines[0].strip() != _FENCE:
        return None, None
    close = next((at for at in range(1, len(lines)) if lines[at].strip() == _FENCE), None)
    return next((at for at in range(1, close or 1) if LINE.match(lines[at].rstrip("\r\n"))), None), close


def with_state(text: str, state: str) -> str | None:
    """The text with nothing but its status line set, which goes into the frontmatter when that has none. None when the
    frontmatter does not end."""
    end = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != _FENCE:
        lines = [f"{_FENCE}{end}", f"{_FENCE}{end}", end, *lines]
    at, close = _find(lines)
    if close is None:
        return None
    lines[close if at is None else at:close if at is None else at + 1] = [f"status: {state}{end}"]
    return "".join(lines)


def _noted(project: Path) -> list[str]:
    try:
        return [str(name) for name in json.loads((project / NOTED).read_text(encoding="utf-8"))["files"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def write(project: Path, name: str, state: str) -> None:
    """Set the status line of the file, noted first: a kill in between leaves the note of a file that is as it was."""
    path, noted = project / name, _noted(project)
    text = with_state(path.read_bytes().decode("utf-8"), state)
    if text is None:
        raise FactoryError("invalid_ticket", f"{path.name}: frontmatter has no closing '---' line")
    if name not in noted:
        write_json(project / NOTED, {"schema": 1, "files": sorted([*noted, name])})
    atomic_write(path, text)


def _git(project: Path, *args: str) -> str:
    """What git prints, line ends as they are; "" when it fails."""
    return subprocess.run(["git", "-C", str(project), "--literal-pathspecs", *args], capture_output=True,
                          check=False).stdout.decode("utf-8", "surrogateescape")


def _text(project: Path, name: str, commit: str | None) -> str:
    """The file in commit as a checkout writes it, or in the working tree; "" when it is not there."""
    if commit is None:
        path = project / name
        return path.read_bytes().decode("utf-8", "surrogateescape") if path.is_file() and not path.is_symlink() else ""
    return _git(project, "cat-file", "--filters", f"{commit}:./{name}")


def marked(project: Path, sha: str, head: str | None = None) -> dict[str, str]:
    """{file: state} for the files in which nothing but the kernel's status line differs between sha and head, or the working
    tree."""
    noted, found = _noted(project), {}
    differ = _git(project, "diff", "--name-only", "--relative", "-z", sha, *([head] if head else []), "--", *noted) if noted else ""
    for name in filter(None, differ.split("\0")):
        old, new = _text(project, name, sha), _text(project, name, head)
        lines = new.splitlines()
        at, _close = _find(lines)
        state = lines[at].partition(":")[2].strip() if at else ""
        if old and state in STATES and with_state(old, state) == new:
            found[name] = state
    return found


def less(project: Path, sha: str, head: str | None = None) -> list[str]:
    """marked() as git pathspecs that leave these files out."""
    return [f":(exclude,literal){name}" for name in marked(project, sha, head)]


@contextmanager
def carried(project: Path) -> Iterator[None]:
    """Around a branch switch or a merge, which git refuses over an edited file: the lines go out of the tree, and into the
    files that are there afterwards."""
    lines = marked(project, "HEAD")
    if lines:
        _git(project, "restore", "--source=HEAD", "--staged", "--worktree", "--", *lines)
    try:
        yield
    finally:
        for name, state in lines.items():
            if (project / name).is_file():
                write(project, name, state)

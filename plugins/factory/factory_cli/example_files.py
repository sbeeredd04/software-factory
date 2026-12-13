"""Frozen example files: the `run:` and `at:` comment lines, and placing a copy for one run.

An example names its command on the first line (`# run:`, `// run:` or `-- run:`). A test
runner that only finds tests inside the package tree (go test, jest) gets a second line,
`// at: <path>`: verify copies the frozen bytes there for the run and removes them after.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

MARKERS = ("#", "//", "--")


def directive(line: str, name: str) -> str | None:
    """The value of a `# name:`, `// name:` or `-- name:` comment line, else None."""
    line = line.strip()
    for marker in MARKERS:
        prefix = f"{marker} {name}:"
        if line.startswith(prefix):
            return line[len(prefix):].strip() or None
    return None


def has_run_line(lines: list[str]) -> bool:
    first = lines[0].strip() if lines else ""
    return first.startswith(tuple(f"{marker} run:" for marker in MARKERS))


def lines(path: Path, skip_name: str) -> list[str] | None:
    """The file's lines, or None for the no-reject note or a binary file."""
    if path.name == skip_name:
        return None
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return None


def place(path: Path, skip_name: str) -> str | None:
    """The repository path on the second line's `at:` directive, else None."""
    text = lines(path, skip_name)
    if not text or len(text) < 2 or not has_run_line(text):
        return None
    return directive(text[1], "at")


def bad_place(where: str, trees: tuple[Path, ...]) -> str | None:
    """Why the example cannot be placed at `where`, or None when it can."""
    rel = Path(where)
    if rel.is_absolute() or ".." in rel.parts:
        return f"at: {where} must be a path inside the project"
    for tree in trees:
        if (tree / rel).exists():
            return f"at: {where} already exists; the frozen example never overwrites a file"
    return None


@contextmanager
def placed(tree: Path, where: str, data: bytes) -> Iterator[Path]:
    """Write the frozen bytes at `where` for the block, then remove them and any folder made."""
    target = tree / where
    made: list[Path] = []
    parent = target.parent
    while not parent.exists():
        made.append(parent)
        parent = parent.parent
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        target.write_bytes(data)
        yield target
    finally:
        target.unlink(missing_ok=True)
        for folder in made:
            with suppress(OSError):
                folder.rmdir()

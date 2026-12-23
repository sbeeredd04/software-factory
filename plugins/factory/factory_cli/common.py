"""Shared kernel helpers: project root, time, JSON I/O, atomic writes, errors.

Every area module uses these so stored documents and CLI output share one shape
(ARCHITECTURE.md AD-4 and Consistency Conventions).
"""

from __future__ import annotations

import errno
import json
import os
import signal
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX platforms
    fcntl = None  # type: ignore[assignment]

STATE_DIR = ".factory"
MIN_PYTHON = (3, 11)


class FactoryError(Exception):
    """A refused operation. The CLI prints {"error": {code, message}} and exits 1."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class Context:
    """Resolved locations for one CLI call.

    project is the checkout the command works in: git runs there, and tests and examples run
    there. home is the checkout whose .factory/ holds the live state (runs, claims, tickets,
    features, intent, config). It is the main worktree when project is a linked worktree (a
    lane), so every lane reads and writes one set of runs; otherwise it is project itself.
    """

    project: Path
    plugin_root: Path
    home: Path | None = None

    @property
    def state(self) -> Path:
        return (self.home or self.project) / STATE_DIR

    @property
    def local_state(self) -> Path:
        """This checkout's own .factory/, for what must not be shared (the base-revert journal)."""
        return self.project / STATE_DIR

    @property
    def lane(self) -> bool:
        """True when the state lives in another checkout's .factory/."""
        return self.home is not None and self.home.resolve() != self.project.resolve()


def _git_out(project: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout


def state_home(project: Path) -> Path:
    """The checkout whose .factory/ holds live state for project.

    A linked worktree (its git dir differs from the common dir) shares the main worktree's
    state, which `git worktree list --porcelain` lists first, when that worktree has a
    .factory/. Anything else (the main worktree, a bare repository's worktree, no git, a main
    worktree with no .factory/) keeps its own.
    """
    dirs = _git_out(project, "rev-parse", "--git-dir", "--git-common-dir")
    lines = (dirs or "").splitlines()
    if len(lines) != 2 or (project / lines[0]).resolve() == (project / lines[1]).resolve():
        return project
    listing = _git_out(project, "worktree", "list", "--porcelain") or ""
    first = listing.split("\n\n", 1)[0].splitlines()
    if not first or not first[0].startswith("worktree ") or "bare" in first[1:]:
        return project
    main = Path(first[0][len("worktree "):]).resolve()
    return main if (main / STATE_DIR).is_dir() else project


def shown(ctx: Context, path: Path) -> str:
    """path relative to the project when inside it, else absolute (shared state in a lane)."""
    try:
        return path.relative_to(ctx.project).as_posix()
    except ValueError:
        return path.as_posix()


def plugin_root() -> Path:
    """The factory plugin directory (parent of factory_cli/)."""
    return Path(__file__).resolve().parent.parent


def resolve_project(explicit: str | None) -> Path:
    """--project, else CLAUDE_PROJECT_DIR, else the git top level of the cwd, else the cwd."""
    if explicit:
        return Path(explicit).resolve()
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=True,
        )
        return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd().resolve()


def now() -> str:
    """ISO-8601 UTC with Z. Tests pin it with FACTORY_NOW."""
    pinned = os.environ.get("FACTORY_NOW")
    if pinned:
        return pinned
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def dumps(doc: Any) -> str:
    """Canonical JSON: 2-space indent, sorted keys, trailing newline. A byte of a file name that is no UTF-8 is escaped, so the
    text can always be written and gives the name back."""
    text = json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False)
    return text.encode("utf-8", "backslashreplace").decode("utf-8") + "\n"


def _planted_fault(path: Path) -> None:
    """FACTORY_FAULT=kill[:part], enospc[:part] or ebusy[:part]: a crash, a full disk, or a write-protected
    file such as a sandboxed .claude/settings.json, before the rename (crash and sandbox tests)."""
    kind, _, part = os.environ.get("FACTORY_FAULT", "").partition(":")
    if kind not in ("kill", "enospc", "ebusy") or part not in path.as_posix():
        return
    if kind == "kill":
        os.kill(os.getpid(), signal.SIGKILL)
    if kind == "ebusy":
        raise OSError(errno.EBUSY, "Device or resource busy (planted)", str(path))
    raise OSError(errno.ENOSPC, "No space left on device (planted)", str(path))


def atomic_write(path: Path, text: str) -> None:
    """Write via a temp file in the same directory, then rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        _planted_fault(path)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_json(path: Path, doc: Any) -> None:
    atomic_write(path, dumps(doc))


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FactoryError("not_found", f"{path} does not exist") from exc
    except json.JSONDecodeError as exc:
        raise FactoryError("corrupt_json", f"{path} is not valid JSON: {exc}") from exc


@contextmanager
def file_lock(path: Path) -> Iterator[None]:
    """Hold an exclusive flock on path (created if absent) for the block."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield


def given() -> str:
    """The words on standard input, which no shell reads; none at a terminal."""
    return "" if sys.stdin.isatty() else sys.stdin.read()


def python_version() -> tuple[int, int]:
    """The running Python version; tests pin it with FACTORY_FAKE_PYTHON=3.10."""
    fake = os.environ.get("FACTORY_FAKE_PYTHON", "")
    parts = fake.split(".")
    if len(parts) == 2 and all(part.isdigit() for part in parts):
        return int(parts[0]), int(parts[1])
    return sys.version_info[0], sys.version_info[1]

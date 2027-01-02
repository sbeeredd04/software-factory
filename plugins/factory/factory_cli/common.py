"""Shared kernel helpers: project root, time, JSON I/O, atomic writes, errors.

Every area module uses these so stored documents and CLI output share one shape
(ARCHITECTURE.md AD-4 and Consistency Conventions).
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import signal
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Iterator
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
# The one list of the folders under .factory/ that only the kernel writes. LIVE is its state: set-up has git ignore it, and land takes
# none of it from a lane. A project may commit the reports. Neither is anybody's change (tier.py), nor open to other hands (protect.py).
LIVE = ("runs/", "cache/", "autopilot/", "queue/")
REPORTS = ("audit/", "profile/")
INSTALLED_FILE = "installed.json"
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
    prog: str = "factory"  # Executable name for displayed commands only.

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


def run_git(project: Path, *args: str) -> str:
    """What a git command prints, or git_failed. A setting of the user's must not change from where git names files."""
    try:
        proc = subprocess.run(["git", "-c", "diff.relative=false", "-C", str(project), *args], capture_output=True, text=True,
                              errors="surrogateescape", check=True)
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {(exc.stderr or '').strip()}") from exc
    return proc.stdout


def local_branch_file(project: Path, branch: str, name: str, limit: int) -> tuple[str, str] | None:
    """Pin a local tip and read one bounded regular file without fetching missing objects."""
    def git(*args: str) -> str:
        return subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", *args], cwd=project,
                              env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
                              check=True, capture_output=True, text=True, encoding="utf-8", timeout=5).stdout

    try:
        tip = git("show-ref", "--verify", "--hash", f"refs/heads/{branch}").strip()
        meta, _, found = git("ls-tree", "-lz", tip, "--", name).partition("\t")
        mode, kind, blob, size = meta.split()
        if found == name + "\0" and mode in ("100644", "100755") and kind == "blob" and int(size) <= limit:
            return tip, git("cat-file", "blob", blob)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def _git_out(project: Path, *args: str) -> str | None:
    try:
        return run_git(project, *args)
    except (OSError, FactoryError):
        return None


_prefixes: dict[Path, str] = {}


def folder(project: Path) -> str:
    """Where the project lies in its repository, such as services/app/; "" at the top of it. Asked once: the guard runs at
    every call of a tool."""
    if project not in _prefixes:
        _prefixes[project] = (_git_out(project, "rev-parse", "--show-prefix") or "").removesuffix("\n")
    return _prefixes[project]


def from_project(project: Path, names: Iterable[str]) -> list[str]:
    """Names as git gives them, from the top of the repository, named from the project: so a pattern, a prefix and every other
    list of the kernel names files. One that lies beside the project's folder starts with ../"""
    inside = folder(project)
    if not inside:
        return list(names)
    return [os.path.relpath(f"/{name}", f"/{inside}") + "/" * name.endswith("/") for name in names]


def git_names(project: Path, *args: str) -> list[str]:
    """The files that a git command with -z lists, named from the project. Some versions of git log end the line before a name."""
    return from_project(project, filter(None, (name.lstrip("\n") for name in run_git(project, *args).split("\0"))))


def changes(project: Path) -> list[tuple[str, str]]:
    """(git's two letters, the file named from the project) for all that no commit holds, in the whole repository."""
    listed = run_git(project, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0")
    entries = [entry for entry in listed if entry]
    return list(zip((entry[:2] for entry in entries), from_project(project, (entry[3:] for entry in entries))))


def worktrees(project: Path) -> list[tuple[Path, str | None]]:
    """(the project's folder there, the branch checked out) for each worktree of the repository, the main one first. The branch
    is "" on a detached HEAD and None for a bare repository, which holds no files."""
    return list(_worktrees(project))


def _worktrees(project: Path) -> Iterator[tuple[Path, str | None]]:
    for block in (_git_out(project, "worktree", "list", "--porcelain") or "").split("\n\n"):
        said = dict(line.partition(" ")[::2] for line in block.splitlines())
        if "worktree" in said:
            branch = None if "bare" in said else said.get("branch", "").removeprefix("refs/heads/")
            yield Path(said["worktree"], folder(project)).resolve(), branch


def state_home(project: Path) -> Path:
    """The checkout whose .factory/ holds live state for project.

    A linked worktree shares the main worktree's state, when the project's folder there has a
    .factory/. Anything else (the main worktree, a bare repository's worktree, no git, a main
    worktree with no .factory/) keeps its own. So does a linked worktree that holds run records
    of its own, which git does not track: it was set up before the main worktree was, and a merge
    of the set-up commit into the main worktree must not hide them. Where the main worktree holds a
    run on the branch checked out here, this is that run's lane, whatever was written into it.
    """
    if project not in _prefixes:
        # Ask for the prefix once. Only Git's exact answer for an ordinary main
        # checkout lets us skip the list, including a check for symlinked Git dirs.
        where = _git_out(project, "rev-parse", "--show-prefix", "--git-dir", "--git-common-dir", "--absolute-git-dir")
        if where and where.count("\n") == 4:  # Fall back to folder() for paths containing newlines.
            _prefixes[project] = where.partition("\n")[0]
            if where == f"\n.git\n.git\n{project.resolve()}/.git\n":
                return project
    main, branch = next(_worktrees(project), (project, None))
    if branch is None or main == project.resolve():
        return project
    shared = (main / STATE_DIR).is_dir() and (not _own_records(project) or _begun_in(main, project))
    return main if shared else project


def _own_records(project: Path) -> bool:
    """True when project holds run records that git does not track there: made in it, not checked out with a branch."""
    found = {path.name for path in (project / STATE_DIR / "runs").glob("*.json")}
    tracked = (_git_out(project, "ls-files", "--", f"{STATE_DIR}/runs") or "").splitlines() if found else []
    return bool(found - {Path(name).name for name in tracked})


def _begun_in(main: Path, project: Path) -> bool:
    """True when the main worktree holds a run on the branch that is checked out in project."""
    branch = (_git_out(project, "branch", "--show-current") or "").strip()
    for path in (main / STATE_DIR / "runs").glob("*.json") if branch else ():
        with contextlib.suppress(OSError, ValueError):
            record = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(record, dict) and record.get("branch") == branch:
                return True
    return False


def shown(ctx: Context, path: Path) -> str:
    """path relative to the project when inside it, else absolute (shared state in a lane)."""
    try:
        return path.relative_to(ctx.project).as_posix()
    except ValueError:
        return path.as_posix()


def plugin_root() -> Path:
    """The factory plugin directory (parent of factory_cli/)."""
    return Path(__file__).resolve().parent.parent


def above(start: Path) -> list[Path]:
    """start and the folders above it, up to the top of its repository; outside any repository only start. The .git of the
    top tells it: git answers nothing about a folder that a branch switch took away."""
    inside = [start, *start.parents]
    top = next((place for place in inside if (place / ".git").exists()), start)
    return inside[:inside.index(top) + 1]


def _set_up_above(start: Path) -> Path | None:
    """The set-up project that start lies in: start itself, else the nearest folder above it in the repository. In a lane the
    same folder of the main worktree counts too, since git may ignore .factory/. Git is asked at the top of the checkout, which
    is there when start is gone."""
    inside = above(start)
    top = inside[-1]

    def found(place: Path) -> Path | None:
        pairs = zip(inside, [place, *place.parents])
        return next((mine for mine, there in pairs if (there / STATE_DIR / INSTALLED_FILE).is_file()), None)

    return found(start) or next((found(main / start.relative_to(top)) for main, _branch in worktrees(top)[:1]), None)


def resolve_project(explicit: str | None, *, session_fallback: bool = True) -> Path:
    """--project, else the set-up project the current folder lies in, else the git top level, else the current folder. A hook
    runs in the folder the session works in, as its commands do, so both find the same one. CLAUDE_PROJECT_DIR, which only a
    hook has, counts where the session has left every project: its runs stay protected."""
    if explicit:
        return Path(explicit).resolve()
    here, began = Path.cwd().resolve(), os.environ.get("CLAUDE_PROJECT_DIR")
    return _set_up_above(here) or (_set_up_above(Path(began).resolve()) if session_fallback and began else None) or above(here)[-1]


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


def temporary_folders() -> list[Path]:
    """The machine's temporary folders, as they are written and as they resolve."""
    roots = {Path(tempfile.gettempdir()), Path("/tmp"), Path("/private/tmp"), Path("/var/folders")}
    return sorted(roots | {root.resolve() for root in roots})


def given() -> str:
    """The words on standard input, which no shell reads; none at a terminal or when it is closed."""
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    try:
        words = sys.stdin.read()
    except UnicodeDecodeError:
        words = None
    if words is None or not is_text(words):  # some locales hand such bytes on instead of refusing them
        raise FactoryError("invalid_text", "standard input must be UTF-8 text")
    return words


def is_text(words: str) -> bool:
    """False when words carry bytes that were not UTF-8: no stored document and no answer can hold them."""
    try:
        words.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def event_text() -> str:
    """What a hook gets on standard input; nothing when that is closed or is no text: a hook never fails on its input."""
    with contextlib.suppress(FactoryError):
        return given()
    return ""


def python_version() -> tuple[int, int]:
    """The running Python version; tests pin it with FACTORY_FAKE_PYTHON=3.10."""
    fake = os.environ.get("FACTORY_FAKE_PYTHON", "")
    parts = fake.split(".")
    if len(parts) == 2 and all(part.isdigit() for part in parts):
        return int(parts[0]), int(parts[1])
    return sys.version_info[0], sys.version_info[1]

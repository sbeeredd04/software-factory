"""The local markdown queue backend (AUTOPILOT-DESIGN 2.1).

The director writes one file per ticket in the backlog folder (config queue.dir, default
`backlog/`), with frontmatter: id (default: the file name), title, status, priority, after,
labels, kind, review, tier, repo. The rest of the file is the body. The CLI writes only the `status`
line, so a person reading the folder sees the queue's state without a tracker.

Everything read from these files is untrusted data. It is parsed, never executed, and never
passed on a command line.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

from factory_cli import status_line, tickets
from factory_cli.common import Context, FactoryError
from factory_cli.context import parse_frontmatter
from factory_cli.status_line import STATES

MAX_BYTES = 256 * 1024


def _list(raw: str) -> list[str]:
    text = (raw or "").strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    return [part.strip().strip("'\"") for part in text.split(",") if part.strip().strip("'\"")]


def _digest(text: str) -> str:
    """Only the field rewritten by set_status is metadata. The body may also say 'status:'."""
    lines = text.splitlines()
    index, _ = status_line._find(lines)
    if index is not None:
        del lines[index]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


RESERVED = {"src", "tests", "test", "lib", "app", ".git", ".factory", ".claude"}


def safe_dir(ctx: Context, folder: str) -> tuple[Path, str]:
    """(absolute path, project-relative posix path) of the queue folder, or invalid_queue_dir.

    The folder holds only tickets: land exempts its *.md files from the clean check, so it must
    not be the project root, sit inside a source, test or state folder, or hold any .py file.
    """
    root = ctx.project.resolve()
    path = (ctx.project / folder).resolve()
    if path == root or root not in path.parents:
        raise FactoryError("invalid_queue_dir", f"queue.dir {folder!r} must be a folder inside the project, not its root")
    rel = path.relative_to(root)
    if rel.parts[0] in RESERVED:
        raise FactoryError("invalid_queue_dir", f"queue.dir {folder!r} lies in {rel.parts[0]}/, which holds code or state")
    if path.is_dir() and next(path.rglob("*.py"), None) is not None:
        raise FactoryError("invalid_queue_dir", f"queue.dir {folder!r} holds .py files; keep tickets in a folder of their own")
    return path, rel.as_posix()


def exempt(ctx: Context, folder: str, dirty: str) -> bool:
    """True when a changed path is a ticket file directly in a valid queue folder."""
    try:
        _path, rel = safe_dir(ctx, folder)
    except FactoryError:
        return False
    return dirty.endswith(".md") and Path(dirty).parent.as_posix() == rel


class LocalBackend:
    """One folder of markdown tickets."""

    name = "local"

    def __init__(self, ctx: Context, folder: str) -> None:
        self.project, self.folder = ctx.project.resolve(), safe_dir(ctx, folder)[0]

    def _files(self) -> list[Path]:
        if not self.folder.is_dir():
            return []
        return sorted(p for p in self.folder.glob("*.md") if p.is_file() and not p.is_symlink())

    def _read(self, path: Path, *, id_only: bool = False) -> dict:
        item: dict = {"id": path.stem, "path": path.as_posix(), "error": None}
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError(f"larger than {MAX_BYTES} bytes")
            text = path.read_text(encoding="utf-8")
            fields, body = parse_frontmatter(text)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            item.update(title="", body="", status="open", digest="", error=f"unreadable: {exc}")
            return item
        item["id"] = (fields.get("id") or path.stem).strip()
        if id_only:
            return item
        item.update(
            title=fields.get("title", "").strip(),
            status=fields.get("status", "").strip() or "open",
            priority=fields.get("priority", "").strip(),
            after_raw=fields.get("after", ""),
            labels=_list(fields.get("labels", "")),
            kind=fields.get("kind", "").strip(),
            review=fields.get("review", "").strip().lower(),
            tier=fields.get("tier", "").strip().lower(),
            repo=fields.get("repo", "").strip(),
            body=body.strip(),
            digest=_digest(text),
            file_digest=hashlib.sha256(text.encode()).hexdigest(),
        )
        if not tickets._valid_id(item["id"]):
            item["error"] = f"id {item['id']!r} must use letters, digits, - _ . only"
        return item

    def source_match(self, ticket: str, origin: dict | None, digest: str | None) -> dict | None:
        """Check only the recorded local branch and its regular file. Never follow links or fetch objects."""
        if not isinstance(origin, dict):
            return None
        name, branch = origin.get("path"), origin.get("branch")
        if not all(isinstance(s, str) and s.isprintable() and len(s) <= 4096 for s in (name, branch)):
            return None
        path = self.project / name
        if path.parent != self.folder or not name.endswith(".md") or Path(name).is_absolute():
            return None

        def git(*args: str) -> str:
            return subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", *args], cwd=self.project,
                                  env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}, check=True, capture_output=True,
                                  text=True, encoding="utf-8").stdout

        try:
            if path.is_symlink() or path.exists():
                return None
            tip = git("show-ref", "--verify", "--hash", f"refs/heads/{branch}").strip()
            meta, _, found = git("ls-tree", "-lz", tip, "--", name).partition("\t")
            mode, kind, blob, size = meta.split()
            if found != name + "\0" or mode not in ("100644", "100755") or kind != "blob" or int(size) > MAX_BYTES:
                return None
            text = git("cat-file", "blob", blob)
            if hashlib.sha256(text.encode()).hexdigest() != origin.get("file_digest") or _digest(text) != digest:
                return None
            fields, _ = parse_frontmatter(text)
            if (fields.get("id") or path.stem).strip() == ticket:
                return {"path": name, "branch": branch, "commit": tip}
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
        return None

    def contains(self, ticket: str, root: Path) -> bool:
        """Check the frontmatter ID using the ticket directory's case rules."""
        for path in self._files():
            key = self._read(path, id_only=True)["id"]
            if key == ticket:
                return True
            if key.lower() == ticket.lower():
                alias = root.with_name(root.name.upper())
                if alias.is_dir() and alias.samefile(root):
                    return True
        return False

    def items(self) -> list[dict]:
        """Every ticket in the folder, in file-name order."""
        found = {}
        for path in self._files():
            item = self._read(path)
            ticket = item["id"]
            if ticket in found:
                found[ticket].update(error="multiple backlog files share this id", digest="ambiguous", ambiguous=True)
            else:
                found[ticket] = item
        return list(found.values())

    def get(self, ticket: str, *, items: list[dict] | None = None) -> dict:
        for item in (self.items() if items is None else items):
            if item["id"] == ticket:
                return item
        raise FactoryError("not_found", f"no backlog ticket with id {ticket!r} in {self.folder.name}/")

    def set_status(self, ticket: str, state: str) -> None:
        """Rewrite only the status line of the ticket's frontmatter (insert it when absent; status_line.py)."""
        if state not in STATES:
            raise FactoryError("invalid_state", f"state must be one of {', '.join(STATES)}")
        item = self.get(ticket)
        if item.get("ambiguous"):
            raise FactoryError("ambiguous_ticket", f"multiple backlog files share id {ticket}")
        status_line.write(self.project, Path(item["path"]).relative_to(self.project).as_posix(), state)


def backend(ctx: Context, queue_cfg: dict) -> LocalBackend:
    """The configured backend. Only `local` exists in stage 1."""
    source = str(queue_cfg.get("source", "local"))
    if source != "local":
        raise FactoryError("unknown_source", f"queue.source {source!r} has no backend yet; only local exists")
    return LocalBackend(ctx, str(queue_cfg.get("dir", "backlog")))

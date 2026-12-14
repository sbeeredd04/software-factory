"""The local markdown queue backend (AUTOPILOT-DESIGN 2.1).

The director writes one file per ticket in the backlog folder (config queue.dir, default
`backlog/`), with frontmatter: id (default: the file name), title, status, priority, after,
labels, kind, tier, repo. The rest of the file is the body. The CLI writes only the `status`
line, so a person reading the folder sees the queue's state without a tracker.

Everything read from these files is untrusted data. It is parsed, never executed, and never
passed on a command line.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from factory_cli import tickets
from factory_cli.common import Context, FactoryError, atomic_write
from factory_cli.context import FENCE, parse_frontmatter

STATES = (
    "open", "claimed", "in progress", "pr open", "merge-ready", "merged to integration",
    "needs-human", "duplicate", "out of scope", "parked",
)
_STATUS_LINE = re.compile(r"^status[ \t]*:.*$")
MAX_BYTES = 256 * 1024


def _list(raw: str) -> list[str]:
    text = (raw or "").strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    return [part.strip().strip("'\"") for part in text.split(",") if part.strip().strip("'\"")]


def _digest(text: str) -> str:
    """sha256 of the file without its status line: a status write is not a change."""
    kept = [line for line in text.splitlines() if not _STATUS_LINE.match(line)]
    return hashlib.sha256("\n".join(kept).encode("utf-8")).hexdigest()


class LocalBackend:
    """One folder of markdown tickets."""

    name = "local"

    def __init__(self, ctx: Context, folder: str) -> None:
        root = ctx.project.resolve()
        path = (ctx.project / folder).resolve()
        if root not in (path, *path.parents):
            raise FactoryError("invalid_queue_dir", f"queue.dir {folder!r} is outside the project")
        self.folder = path

    def _files(self) -> list[Path]:
        if not self.folder.is_dir():
            return []
        return sorted(p for p in self.folder.glob("*.md") if p.is_file() and not p.is_symlink())

    def _read(self, path: Path) -> dict:
        item: dict = {"id": path.stem, "path": path.as_posix(), "error": None}
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError(f"larger than {MAX_BYTES} bytes")
            text = path.read_text(encoding="utf-8")
            fields, body = parse_frontmatter(text)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            item.update(title="", body="", status="open", digest="", error=f"unreadable: {exc}")
            return item
        item.update(
            id=(fields.get("id") or path.stem).strip(),
            title=fields.get("title", "").strip(),
            status=fields.get("status", "").strip() or "open",
            priority=fields.get("priority", "").strip(),
            after_raw=fields.get("after", ""),
            labels=_list(fields.get("labels", "")),
            kind=fields.get("kind", "").strip(),
            tier=fields.get("tier", "").strip().lower(),
            repo=fields.get("repo", "").strip(),
            body=body.strip(),
            digest=_digest(text),
        )
        if not tickets._valid_id(item["id"]):
            item["error"] = f"id {item['id']!r} must use letters, digits, - _ . only"
        return item

    def items(self) -> list[dict]:
        """Every ticket in the folder, in file-name order."""
        return [self._read(path) for path in self._files()]

    def get(self, ticket: str) -> dict:
        for item in self.items():
            if item["id"] == ticket:
                return item
        raise FactoryError("not_found", f"no backlog ticket with id {ticket!r} in {self.folder.name}/")

    def set_status(self, ticket: str, state: str) -> None:
        """Rewrite only the status line of the ticket's frontmatter (insert it when absent)."""
        if state not in STATES:
            raise FactoryError("invalid_state", f"state must be one of {', '.join(STATES)}")
        path = Path(self.get(ticket)["path"])
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        if not lines or lines[0].strip() != FENCE:
            lines = [f"{FENCE}\n", f"{FENCE}\n", "\n", *lines]
        close = next((i for i in range(1, len(lines)) if lines[i].strip() == FENCE), None)
        if close is None:
            raise FactoryError("invalid_ticket", f"{path.name}: frontmatter has no closing '---' line")
        new = f"status: {state}\n"
        for index in range(1, close):
            if _STATUS_LINE.match(lines[index].rstrip("\r\n")):
                lines[index] = new
                break
        else:
            lines.insert(close, new)
        atomic_write(path, "".join(lines))


def backend(ctx: Context, queue_cfg: dict) -> LocalBackend:
    """The configured backend. Only `local` exists in stage 1."""
    source = str(queue_cfg.get("source", "local"))
    if source != "local":
        raise FactoryError("unknown_source", f"queue.source {source!r} has no backend yet; only local exists")
    return LocalBackend(ctx, str(queue_cfg.get("dir", "backlog")))

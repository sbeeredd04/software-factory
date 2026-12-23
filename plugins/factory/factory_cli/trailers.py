"""Record-only commit trailers for a sealed or landed run (approved by the director, 2026-12-13).

Two plain lines for the merge commit or the pull request body:

    Factory-Verify: <verdict> <sha256 prefix of the verified patch>
    Factory-Feature: <feature ids linked to the ticket, or none>

They record what was verified; nothing reads them back and no gate depends on them.
"""

from __future__ import annotations

import hashlib
import subprocess
from collections.abc import Sequence

from factory_cli import features, status_line, untracked
from factory_cli.common import Context

DIGEST_CHARS = 12
EMPTY = hashlib.sha256().hexdigest()[:DIGEST_CHARS]  # no patch at all
UNKNOWN = "unknown"  # git could not read it


def _git(ctx: Context, *args: str) -> bytes | None:
    proc = subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True)
    return proc.stdout if proc.returncode == 0 else None


def patch_digest(ctx: Context, base: str, head: str | None = None, less: Sequence[str] = ()) -> str:
    """sha256 prefix of `git diff --binary base [head]`, outside .factory/. With no head the
    working tree is the patch, so untracked files count too (path, then bytes). less: more pathspecs."""
    digest = hashlib.sha256()
    diff = _git(ctx, "diff", "--binary", base, *([head] if head else []), "--", ".", ":(exclude).factory", *less,
                *status_line.less(ctx.project, base, head))
    if diff is None:
        return UNKNOWN
    digest.update(diff)
    if head is None:
        for name in untracked.split(ctx.project, less=less)[0]:
            path = ctx.project / name
            digest.update(b"\0" + name.encode("utf-8", "surrogateescape") + b"\0")
            if path.is_file():
                with path.open("rb") as handle:  # in parts: a person's untracked file can be large
                    hashlib.file_digest(handle, lambda: digest)
    return digest.hexdigest()[:DIGEST_CHARS]


def _verdict(record: dict) -> str:
    for entry in reversed(record.get("history") or []):
        detail = entry.get("detail")
        if entry.get("event") == "verdict" and isinstance(detail, dict) and detail.get("verdict"):
            return str(detail["verdict"])
    return "none"


def _features(ctx: Context, ticket: str) -> str:
    feats = features.load(ctx) or {}
    linked = sorted(fid for fid, entry in feats.items() if entry.get("ticket") == ticket)
    return ",".join(linked) or "none"


def lines(ctx: Context, record: dict, head: str | None = None) -> list[str]:
    digest = patch_digest(ctx, str(record.get("base_sha") or "HEAD"), head)
    return [f"Factory-Verify: {_verdict(record)} {digest}",
            f"Factory-Feature: {_features(ctx, record['ticket'])}"]

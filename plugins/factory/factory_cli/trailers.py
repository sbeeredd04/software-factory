"""Record-only commit trailers for a sealed or landed run (pending director sign-off).

Two plain lines for the merge commit or the pull request body:

    Factory-Verify: <verdict> <sha256 prefix of the verified patch>
    Factory-Feature: <feature ids linked to the ticket, or none>

They record what was verified; nothing reads them back and no gate depends on them.
"""

from __future__ import annotations

import hashlib
import subprocess

from factory_cli import features
from factory_cli.common import Context

DIGEST_CHARS = 12


def patch_digest(ctx: Context, base: str, head: str | None = None) -> str:
    """sha256 prefix of `git diff --binary base [head]` (the working tree when head is None)."""
    args = ["git", "-C", str(ctx.project), "diff", "--binary", base, *([head] if head else []), "--", ".",
            ":(exclude).factory"]
    proc = subprocess.run(args, capture_output=True)
    if proc.returncode != 0:
        return "unknown"
    return hashlib.sha256(proc.stdout).hexdigest()[:DIGEST_CHARS]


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

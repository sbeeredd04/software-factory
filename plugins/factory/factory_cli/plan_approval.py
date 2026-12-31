"""An attended decision on one high-tier plan, separate from merge authority."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import stat
from pathlib import Path

from factory_cli import binding, intent, tickets
from factory_cli.common import Context, FactoryError


def _file(path: Path) -> tuple[int, str] | None:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(mode):
        return mode, os.readlink(path)
    if not stat.S_ISREG(mode):
        raise FactoryError("invalid_plan_approval", "a plan input is not a regular file or link")
    with path.open("rb") as source:
        return mode & 0o111, hashlib.file_digest(source, "sha256").hexdigest()


def _scope(ctx: Context, record: dict, plan: str, protected: list[str] | None = None) -> str:
    from factory_cli import assignment, tier, unmerged

    ticket = record["ticket"]
    active, _ = intent.current(intent.read_entries(ctx))
    if protected is None:
        protected = tier.protected_changes(ctx, record)
    try:
        documents = []
        for root in tickets.roots(ctx):
            path = root / ticket / tickets.TICKET_FILE
            documents.append(_file(path.resolve(strict=True) if path.is_symlink() else path))
        changes = {name: _file(ctx.project / name) for name in protected}
    except (OSError, RuntimeError) as exc:
        raise FactoryError("invalid_plan_approval", "cannot read the proposed scope") from exc
    data = [ticket, unmerged.checked_out(ctx), record["branch"], record["base_sha"], plan, documents,
            tickets.lock_id(ctx, ticket), assignment.plan_scope(ctx, ticket), active, changes]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def request(ctx: Context, record: dict, plan: str) -> dict:
    if record["tier"] != "high" or record["phase"] not in ("plan", "build") or not plan.strip():
        raise FactoryError("invalid_plan_approval", "--plan needs a named high-tier plan or build decision")
    if any(e["event"] == "drafted" for e in record.get("history", [])):
        if not binding.judged_by(record):
            raise FactoryError("unfrozen_examples", "Freeze the submitted examples before requesting plan approval.")
        tickets.require_lock(ctx, record)
    plan = plan.strip()
    return {"id": secrets.token_hex(16), "plan": plan, "scope": _scope(ctx, record, plan)}


def matches(ctx: Context, record: dict, approval: dict | None, *, protected: list[str] | None = None) -> bool:
    if not approval or record.get("tier") != "high":
        return False
    return approval["scope"] == _scope(ctx, record, approval["plan"], protected)


def accept(ctx: Context, record: dict, key: str) -> dict:
    pending = record.get("plan_request")
    if not pending or key != pending["id"] or not matches(ctx, record, pending):
        raise FactoryError("invalid_plan_approval", "no matching current plan request. Check the original checkout, parked question "
                           "and scope. Resume without approval to propose a revised plan.")
    return pending


def check_protected(ctx: Context, record: dict) -> None:
    """Cover manual verdicts and changes made during protected verification."""
    from factory_cli import tier

    paths = tier.protected_changes(ctx, record)
    if (paths or record.get("approved_plan")) and not matches(ctx, record, record.get("approved_plan"), protected=paths):
        raise FactoryError("approval_required", "the scope needs approval. Record a mismatch "
                           "verdict to park this verification, then resume and request the exact plan.")

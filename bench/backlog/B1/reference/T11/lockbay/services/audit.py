"""The audit trail. Every command that changes data records one line per change."""
from __future__ import annotations

from lockbay.db import audit_repo


def record(conn, day: str, action: str, detail: str) -> None:
    audit_repo.audit_insert(conn, day, action, detail)


def latest(conn, limit: int = 20) -> list[str]:
    rows = audit_repo.audit_latest(conn, limit)
    return [f"{row['day']} | {row['action']} | {row['detail']}" for row in rows]

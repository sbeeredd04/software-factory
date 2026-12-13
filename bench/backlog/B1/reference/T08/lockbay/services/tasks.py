"""Staff follow-up tasks, optionally about a tenant. The task list shows open tasks due on or
before a day, earliest due first; tasks past their due day are marked overdue."""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import NotFound, Refused
from lockbay.db import tasks_repo
from lockbay.services import audit, tenants


def add(conn, text: str, due_text: str, tenant_id: str | None, day: str) -> list[str]:
    body = ids.name(text, "task", limit=200)
    due = dates.parse_day(due_text).isoformat()
    who = tenants.get(conn, tenant_id)["id"] if tenant_id else None
    task_id = tasks_repo.insert(conn, who, due, body)
    audit.record(conn, day, "task", f"#{task_id} due {due}")
    return [f"task {task_id} due {due}"]


def finish(conn, task_id: int, day_text: str) -> list[str]:
    row = tasks_repo.get(conn, task_id)
    if row is None:
        raise NotFound(f"no task {task_id}")
    if row["done_on"]:
        raise Refused(f"task {task_id} was done on {row['done_on']}")
    day = dates.parse_day(day_text).isoformat()
    tasks_repo.finish(conn, task_id, day)
    audit.record(conn, day, "task-done", f"#{task_id}")
    return [f"task {task_id} done"]


def listing(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = [row for row in tasks_repo.open_tasks(conn) if row["due_on"] <= day]
    if not rows:
        return ["no tasks"]
    out = []
    for row in rows:
        mark = " | overdue" if row["due_on"] < day else ""
        out.append(f"{row['id']} | {row['due_on']} | {row['tenant_id'] or '-'} | {row['text']}{mark}")
    return out

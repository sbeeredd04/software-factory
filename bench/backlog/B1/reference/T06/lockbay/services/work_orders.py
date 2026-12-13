"""Maintenance work orders on units (a broken latch, a leaking roof). They are a to-do list for
the maintenance crew and do not change whether a unit can be rented."""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import NotFound, Refused
from lockbay.db import ops_repo
from lockbay.services import audit, units


def open_order(conn, unit_id: str, text: str, day_text: str) -> list[str]:
    unit = units.get(conn, unit_id)
    body = ids.name(text, "work order", limit=200)
    day = dates.parse_day(day_text).isoformat()
    order_id = ops_repo.work_order_insert(conn, unit["id"], day, body)
    audit.record(conn, day, "work-order", f"{unit['id']} #{order_id}")
    return [f"work order {order_id} opened for {unit['id']}"]


def close(conn, order_id: int, day_text: str) -> list[str]:
    row = ops_repo.work_order_get(conn, order_id)
    if row is None:
        raise NotFound(f"no work order {order_id}")
    if row["closed_on"]:
        raise Refused(f"work order {order_id} was closed on {row['closed_on']}")
    day = dates.parse_day(day_text).isoformat()
    if day < row["opened_on"]:
        raise Refused(f"work order {order_id} was opened on {row['opened_on']}")
    ops_repo.work_order_close(conn, order_id, day)
    audit.record(conn, day, "work-order-closed", f"#{order_id}")
    return [f"work order {order_id} closed"]


def listing(conn, open_only: bool) -> list[str]:
    rows = ops_repo.work_orders(conn, open_only)
    if not rows:
        return ["no work orders"]
    out = []
    for row in rows:
        state = f"closed {row['closed_on']}" if row["closed_on"] else "open"
        out.append(f"{row['id']} | {row['unit_id']} | {row['opened_on']} | {state} | {row['text']}")
    return out

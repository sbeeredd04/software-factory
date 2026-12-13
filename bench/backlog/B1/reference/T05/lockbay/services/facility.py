"""Facility details printed on reports and letters: its name and phone number."""
from __future__ import annotations

from lockbay.core import ids
from lockbay.db import ops_repo
from lockbay.services import audit

DEFAULT_NAME = "Lockbay Self Storage"


def show(conn) -> list[str]:
    name = ops_repo.setting(conn, "facility_name", DEFAULT_NAME)
    phone = ops_repo.setting(conn, "facility_phone", "-")
    return [f"name | {name}", f"phone | {phone}"]


def update(conn, name: str | None, phone: str | None, day: str) -> list[str]:
    if name is not None:
        ops_repo.set_setting(conn, "facility_name", ids.name(name))
    if phone is not None:
        ops_repo.set_setting(conn, "facility_phone", ids.phone(phone) or "-")
    audit.record(conn, day, "facility", "updated")
    return show(conn)

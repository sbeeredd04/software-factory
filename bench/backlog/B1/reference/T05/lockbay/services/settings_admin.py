"""Facility settings that the desk may change from the command line.

Known settings and what they take:

    facility_name    the facility's name (printed on letters, receipts and agreements)
    facility_phone   a phone number, printed on letters
    office_email     the address emails are sent from
    office_hours     free text such as "9-17 Mon-Sat", printed on announcements by the relay

Unknown keys are refused, so a typo cannot store a setting nothing reads.
"""
from __future__ import annotations

from lockbay.core import ids
from lockbay.core.errors import BadInput
from lockbay.db import ops_repo
from lockbay.services import audit

KNOWN = ("facility_name", "facility_phone", "office_email", "office_hours")


def clean(key: str, value: str) -> str:
    if key == "facility_phone":
        return ids.phone(value) or "-"
    if key == "office_email":
        return ids.email(value)
    return ids.name(value, key)


def set_value(conn, key: str, value: str, day: str) -> list[str]:
    name = (key or "").strip().lower()
    if name not in KNOWN:
        raise BadInput(f"unknown setting: {key!r}")
    stored = clean(name, value)
    ops_repo.set_setting(conn, name, stored)
    audit.record(conn, day, "setting", name)
    return [f"{name} = {stored}"]


def listing(conn) -> list[str]:
    return [f"{key} | {ops_repo.setting(conn, key, '-')}" for key in KNOWN]

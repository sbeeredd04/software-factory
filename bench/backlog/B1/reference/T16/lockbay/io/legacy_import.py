"""One-time import of accounts exported from the facility's previous system.

The legacy export is a CSV with the header
Account,Name,Email,Phone,Unit,Dims,Rate,MoveIn,Balance
one row per rented unit. Account is the old account number (digits); the tenant id becomes
"acct-" plus that number. Rows with the same account are one tenant with several units. Units
are created when missing (they must be available otherwise). Each row opens a lease from MoveIn
at Rate without a move-in invoice. Balance is what the account owed or (negative) had in credit
on the import day; it is given once per account, on its first row, and left empty on the others.
A positive balance becomes an invoice of kind "opening" for the first lease, issued and due on
the import day, with the amount as its rent. A negative balance becomes a payment of method
"opening". The import is all or nothing.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, LockbayError
from lockbay.core.money import fmt, parse_amount
from lockbay.db import invoices_repo, leases_repo, payments_repo, tenants_repo, units_repo
from lockbay.services import audit, sizes, tenants, units

HEADER = ["Account", "Name", "Email", "Phone", "Unit", "Dims", "Rate", "MoveIn", "Balance"]
ACCOUNT = re.compile(r"^\d{1,8}$")


def read(path: str) -> list[dict]:
    file = Path(path)
    if not file.exists():
        raise BadInput(f"no file {path}")
    with file.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADER:
            raise BadInput(f"header must be {','.join(HEADER)}")
        return list(reader)


def parse_balance(text: str) -> int:
    value = (text or "").strip()
    if not value:
        return 0
    negative = value.startswith("-")
    cents = parse_amount(value.lstrip("-"), allow_zero=True)
    return -cents if negative else cents


def ensure_tenant(conn, account: str, row: dict, day: str) -> str:
    tenant_id = f"acct-{account}"
    if tenants_repo.get(conn, tenant_id) is None:
        tenants.add(conn, tenant_id, row["Name"], row["Email"], row["Phone"] or None, day)
    return tenant_id


def ensure_unit(conn, row: dict, day: str) -> str:
    unit_id = ids.unit_id(row["Unit"])
    existing = units_repo.get(conn, unit_id)
    if existing is None:
        units.add(conn, unit_id, row["Dims"], row["Rate"], False, day)
        return unit_id
    if existing["status"] != units.AVAILABLE:
        raise BadInput(f"unit {unit_id} is not available")
    width, depth = sizes.parse_dims(row["Dims"])
    if (width, depth) != (existing["width_ft"], existing["depth_ft"]):
        raise BadInput(f"unit {unit_id} has other dimensions")
    return unit_id


def import_row(conn, row: dict, day: str, first_lease: dict) -> None:
    account = (row["Account"] or "").strip()
    if not ACCOUNT.match(account):
        raise BadInput(f"bad account: {row['Account']!r}")
    tenant_id = ensure_tenant(conn, account, row, day)
    unit_id = ensure_unit(conn, row, day)
    start = dates.parse_day(row["MoveIn"]).isoformat()
    if start > day:
        raise BadInput(f"move-in {start} is after the import day")
    rate = parse_amount(row["Rate"])
    lease_id = leases_repo.insert(conn, unit_id, tenant_id, start, rate, None, None)
    units.mark(conn, unit_id, units.OCCUPIED)
    balance = parse_balance(row["Balance"])
    if account in first_lease:
        if balance:
            raise BadInput(f"account {account} has a balance on more than one row")
        return
    first_lease[account] = lease_id
    if balance > 0:
        invoices_repo.insert(conn, lease_id=lease_id, tenant_id=tenant_id, period=dates.month_key(dates.parse_day(day)),
                             kind="opening", issued_on=day, due_on=day, lines=[("rent", balance)])
    elif balance < 0:
        payments_repo.insert(conn, tenant_id, day, -balance, "opening")


def run(conn, path: str, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = read(path)
    first_lease: dict = {}
    for line, row in enumerate(rows, start=2):
        try:
            import_row(conn, row, day, first_lease)
        except LockbayError as exc:
            raise type(exc)(f"line {line}: {exc.message}") from exc
    owed = sum(parse_balance(r["Balance"]) for r in rows)
    audit.record(conn, day, "import-legacy", f"{len(first_lease)} accounts {len(rows)} leases {fmt(owed)}")
    return [f"imported {len(first_lease)} accounts, {len(rows)} leases"]

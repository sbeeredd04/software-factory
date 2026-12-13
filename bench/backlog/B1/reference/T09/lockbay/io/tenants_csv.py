"""Tenants to and from CSV.

Export: id,name,email,phone,gate_code,active_leases, one row per tenant by id.

Import: a file with the header id,name,email,phone (phone may be empty). Each row becomes a
tenant exactly as `add-tenant` would make it, gate code included, in file order. The import is
all or nothing: when any row is bad, or an id already exists or repeats in the file, nothing is
added and the error names the line (the header is line 1).
"""
from __future__ import annotations

import csv
from pathlib import Path

from lockbay.core.errors import BadInput, LockbayError
from lockbay.db import tenants_repo
from lockbay.services import tenants

HEADER = ["id", "name", "email", "phone", "gate_code", "active_leases"]
IMPORT_HEADER = ["id", "name", "email", "phone"]


def export(conn, path: str) -> list[str]:
    rows = tenants_repo.listing(conn)
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        for row in rows:
            writer.writerow([row["id"], row["name"], row["email"], row["phone"] or "", row["gate_code"],
                             tenants.active_lease_count(conn, row["id"])])
    noun = "tenant" if len(rows) == 1 else "tenants"
    return [f"exported {len(rows)} {noun}"]


def read_rows(path: str) -> list[dict]:
    file = Path(path)
    if not file.exists():
        raise BadInput(f"no file {path}")
    with file.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != IMPORT_HEADER:
            raise BadInput(f"header must be {','.join(IMPORT_HEADER)}")
        return list(reader)


def import_tenants(conn, path: str, day: str) -> list[str]:
    rows = read_rows(path)
    seen = set()
    codes = []
    for line, row in enumerate(rows, start=2):
        tenant_id = (row["id"] or "").strip().lower()
        if tenant_id in seen:
            raise BadInput(f"line {line}: tenant {tenant_id} repeats")
        seen.add(tenant_id)
        try:
            tenants.add(conn, row["id"] or "", row["name"] or "", row["email"] or "", row["phone"] or None, day)
        except LockbayError as exc:
            raise type(exc)(f"line {line}: {exc.message}") from exc
        codes.append(tenants_repo.get(conn, tenant_id)["gate_code"])
    noun = "tenant" if len(rows) == 1 else "tenants"
    lines = [f"imported {len(rows)} {noun}"]
    if codes:
        lines.append(f"gate codes {codes[0]} to {codes[-1]}")
    return lines

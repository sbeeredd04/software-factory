"""Tenant commands: add-tenant, contact, tenants, find-tenant, tenant, export-tenants, notes."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import tenants_csv
from lockbay.services import notes, tenants


def _add(conn, args):
    return tenants.add(conn, args.tenant, args.name, args.email, args.phone, day_of(args.on))


def _contact(conn, args):
    return tenants.update_contact(conn, args.tenant, args.email, args.phone, day_of(args.on))


def _list(conn, args):
    return tenants.listing(conn)


def _find(conn, args):
    return tenants.find(conn, args.text)


def _show(conn, args):
    return tenants.show(conn, args.tenant)


def _export(conn, args):
    return tenants_csv.export(conn, args.file)


def _note(conn, args):
    return notes.add(conn, args.tenant, args.text, day_of(args.on))


def _notes(conn, args):
    return notes.listing(conn, args.tenant)


def register(sub) -> None:
    p = command(sub, "add-tenant", _add, "add a tenant")
    p.add_argument("tenant")
    p.add_argument("name")
    p.add_argument("--email", required=True)
    p.add_argument("--phone")
    add_day(p)
    p = command(sub, "contact", _contact, "change a tenant's email or phone")
    p.add_argument("tenant")
    p.add_argument("--email")
    p.add_argument("--phone")
    add_day(p)
    command(sub, "tenants", _list, "list tenants")
    p = command(sub, "find-tenant", _find, "find tenants by id, name, email or phone")
    p.add_argument("text")
    p = command(sub, "tenant", _show, "show one tenant")
    p.add_argument("tenant")
    p = command(sub, "export-tenants", _export, "write tenants to a CSV file")
    p.add_argument("file")
    p = command(sub, "note", _note, "add a note to a tenant")
    p.add_argument("tenant")
    p.add_argument("text")
    add_day(p)
    p = command(sub, "notes", _notes, "list a tenant's notes")
    p.add_argument("tenant")

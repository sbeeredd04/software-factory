"""Billing commands: bill, invoice, invoices, assess-fees, export-invoices."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import invoices_csv
from lockbay.services import billing, invoices, late_fees, tenants


def _bill(conn, args):
    return billing.bill_month(conn, args.month)


def _invoice(conn, args):
    return invoices.show(conn, args.invoice)


def _invoices(conn, args):
    tenant = tenants.get(conn, args.tenant)
    return invoices.listing(conn, tenant["id"])


def _fees(conn, args):
    return late_fees.assess(conn, day_of(args.on))


def _export(conn, args):
    return invoices_csv.export(conn, args.month, args.file)


def register(sub) -> None:
    p = command(sub, "bill", _bill, "create the monthly invoices")
    p.add_argument("--month", required=True)
    p = command(sub, "invoice", _invoice, "show one invoice")
    p.add_argument("invoice", type=int)
    p = command(sub, "invoices", _invoices, "list a tenant's invoices")
    p.add_argument("tenant")
    p = command(sub, "assess-fees", _fees, "charge late fees")
    add_day(p)
    p = command(sub, "export-invoices", _export, "write a month's invoices to a CSV file")
    p.add_argument("month")
    p.add_argument("file")

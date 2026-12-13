"""Commands for own insurance certificates, incidents, tenant import and the unit, tenant,
size and credit reports."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import tenants_csv
from lockbay.reports import credit_balances, revenue_by_size, tenant_card, unit_history
from lockbay.services import incidents, own_insurance


def _own(conn, args):
    return own_insurance.add(conn, args.lease, args.insurer, args.policy, args.expires, day_of(args.on))


def _certs(conn, args):
    return own_insurance.listing(conn, args.lease)


def _expiring(conn, args):
    return own_insurance.expiring(conn, day_of(args.on))


def _incident(conn, args):
    return incidents.report(conn, args.kind, args.text, args.unit, day_of(args.on))


def _resolve(conn, args):
    return incidents.resolve(conn, args.incident, day_of(args.on))


def _incidents(conn, args):
    return incidents.listing(conn, args.open)


def _unit_history(conn, args):
    return unit_history.report(conn, args.unit, day_of(args.on))


def _tenant_card(conn, args):
    return tenant_card.report(conn, args.tenant, day_of(args.on))


def _by_size(conn, args):
    return revenue_by_size.report(conn, args.month)


def _credit(conn, args):
    return credit_balances.report(conn)


def _import_tenants(conn, args):
    return tenants_csv.import_tenants(conn, args.file, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "own-insurance", _own, "record the tenant's own insurance for a lease")
    p.add_argument("lease", type=int)
    p.add_argument("--insurer", required=True)
    p.add_argument("--policy", required=True)
    p.add_argument("--expires", required=True)
    add_day(p)
    p = command(sub, "certs", _certs, "insurance certificates of a lease")
    p.add_argument("lease", type=int)
    p = command(sub, "expiring-certs", _expiring, "own insurance about to expire")
    add_day(p)
    p = command(sub, "incident", _incident, "record an incident: KIND TEXT")
    p.add_argument("kind")
    p.add_argument("text")
    p.add_argument("--unit")
    add_day(p)
    p = command(sub, "resolve-incident", _resolve, "mark an incident resolved")
    p.add_argument("incident", type=int)
    add_day(p)
    p = command(sub, "incidents", _incidents, "list incidents")
    p.add_argument("--open", action="store_true")
    p = command(sub, "unit-history", _unit_history, "every lease of a unit")
    p.add_argument("unit")
    add_day(p)
    p = command(sub, "tenant-card", _tenant_card, "one page about a tenant")
    p.add_argument("tenant")
    add_day(p)
    p = command(sub, "revenue-by-size", _by_size, "billing of a month by size class")
    p.add_argument("--month", required=True)
    command(sub, "credit-balances", _credit, "tenants holding credit")
    p = command(sub, "import-tenants", _import_tenants, "add tenants from a CSV file")
    p.add_argument("file")
    add_day(p)

"""Commands for promises to pay, budgets, the KPI summary, and the retention, promotion, pricing, stock and
inactive-tenant reports, plus the journal and gate log exports."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.core.errors import BadInput
from lockbay.io import gate_log_csv, journal_csv
from lockbay.reports import inactive_tenants, kpis, promo_performance, rate_per_sqft, retention, stock_report
from lockbay.services import budgets, promises

PROMISE_STATES = ("pending", "kept", "broken")


def _promise(conn, args):
    return promises.make(conn, args.tenant, args.amount, args.by, day_of(args.on))


def _promises(conn, args):
    if args.status and args.status not in PROMISE_STATES:
        raise BadInput(f"status must be one of {', '.join(PROMISE_STATES)}")
    return promises.listing(conn, day_of(args.on), args.status)


def _budget(conn, args):
    return budgets.set_budget(conn, args.month, args.account, args.amount, day_of(args.on))


def _budget_report(conn, args):
    return budgets.report(conn, args.month)


def _retention(conn, args):
    return retention.report(conn, day_of(args.on))


def _kpis(conn, args):
    return kpis.report(conn, day_of(args.on))


def _promo_perf(conn, args):
    return promo_performance.report(conn)


def _per_sqft(conn, args):
    return rate_per_sqft.report(conn)


def _stock(conn, args):
    return stock_report.report(conn, args.low)


def _inactive(conn, args):
    return inactive_tenants.report(conn, day_of(args.on), args.days)


def _export_journal(conn, args):
    return journal_csv.export(conn, args.month)


def _export_gate(conn, args):
    return gate_log_csv.export(conn, args.start, args.end)


def register(sub) -> None:
    p = command(sub, "promise", _promise, "record a promise to pay: TENANT AMOUNT --by DAY")
    p.add_argument("tenant")
    p.add_argument("amount")
    p.add_argument("--by", required=True)
    add_day(p)
    p = command(sub, "promises", _promises, "promises to pay and whether they were kept")
    p.add_argument("--status")
    add_day(p)
    p = command(sub, "budget", _budget, "set an income budget for a month")
    p.add_argument("--month", required=True)
    p.add_argument("--account", required=True)
    p.add_argument("--amount", required=True)
    add_day(p)
    p = command(sub, "budget-report", _budget_report, "a month against its budget")
    p.add_argument("--month", required=True)
    p = command(sub, "kpis", _kpis, "the weekly numbers on one screen")
    add_day(p)
    p = command(sub, "retention", _retention, "leases still open by move-in month")
    add_day(p)
    command(sub, "promo-performance", _promo_perf, "move-ins and discounts by promotion")
    command(sub, "rate-per-sqft", _per_sqft, "street rate per square foot by size class")
    p = command(sub, "stock", _stock, "retail stock on hand")
    p.add_argument("--low", type=int)
    p = command(sub, "inactive-tenants", _inactive, "tenants without a lease for a long time")
    p.add_argument("--days", type=int, default=365)
    add_day(p)
    p = command(sub, "export-journal", _export_journal, "a month's journal as CSV")
    p.add_argument("--month", required=True)
    p = command(sub, "export-gate-log", _export_gate, "gate checks as CSV")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)

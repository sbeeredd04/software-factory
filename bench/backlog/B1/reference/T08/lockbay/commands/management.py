"""Management commands: write-offs, rent reviews, occupancy snapshots, unit administration,
rental agreements, month-end close, gate activity and the lease export."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.core.errors import BadInput
from lockbay.io import leases_csv
from lockbay.reports import gate_activity, month_close
from lockbay.services import agreement, rate_sweep, snapshots, unit_admin, write_offs


def _write_off(conn, args):
    return write_offs.write_off(conn, args.invoice, args.reason, day_of(args.on))


def _write_offs(conn, args):
    return write_offs.listing(conn, args.month)


def _sweep(conn, args):
    if args.notice is None:
        raise BadInput("--notice is required")
    return rate_sweep.sweep(conn, args.percent, args.notice)


def _pending(conn, args):
    return rate_sweep.pending(conn, day_of(args.on))


def _snapshot(conn, args):
    return snapshots.take(conn, day_of(args.on))


def _trend(conn, args):
    return snapshots.trend(conn, args.start, args.end)


def _rename(conn, args):
    return unit_admin.rename(conn, args.old, args.new, day_of(args.on))


def _set_rates(conn, args):
    return unit_admin.set_rates(conn, args.size, args.rate, day_of(args.on))


def _agreement(conn, args):
    return agreement.render(conn, args.lease)


def _close(conn, args):
    return month_close.report(conn, args.month)


def _gate_activity(conn, args):
    return gate_activity.report(conn, args.start, args.end)


def _export_leases(conn, args):
    return leases_csv.export(conn, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "write-off", _write_off, "write off what is left on an invoice")
    p.add_argument("invoice", type=int)
    p.add_argument("--reason", required=True)
    add_day(p)
    p = command(sub, "write-offs", _write_offs, "written-off invoices")
    p.add_argument("--month")
    p = command(sub, "rate-sweep", _sweep, "raise long-standing leases by a percentage")
    p.add_argument("--percent", required=True)
    p.add_argument("--notice")
    p = command(sub, "pending-increases", _pending, "announced increases not yet in effect")
    add_day(p)
    p = command(sub, "snapshot", _snapshot, "store today's occupancy")
    add_day(p)
    p = command(sub, "occupancy-trend", _trend, "stored occupancy snapshots")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p = command(sub, "rename-unit", _rename, "give a never-leased unit a new id")
    p.add_argument("old")
    p.add_argument("new")
    add_day(p)
    p = command(sub, "set-rates", _set_rates, "street rate of a whole size class")
    p.add_argument("--size", required=True)
    p.add_argument("--rate", required=True)
    add_day(p)
    p = command(sub, "agreement", _agreement, "print the rental agreement of a lease")
    p.add_argument("lease", type=int)
    p = command(sub, "month-close", _close, "month-end figures")
    p.add_argument("--month", required=True)
    p = command(sub, "gate-activity", _gate_activity, "gate checks per day")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p = command(sub, "export-leases", _export_leases, "leases as CSV")
    add_day(p, help_text="rates as of this day")

"""Front-desk commands: staff and shifts, key loans, move-out reasons, id checks, printing the
day's letters and the unit export."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import units_csv
from lockbay.services import id_checks, key_loans, mail_merge, move_out_reasons, staff


def _staff_add(conn, args):
    return staff.add(conn, args.staff, args.name, args.role, day_of(args.on))


def _staff_list(conn, args):
    return staff.listing(conn)


def _clock_in(conn, args):
    return staff.clock_in(conn, args.staff, args.at, day_of(args.on))


def _clock_out(conn, args):
    return staff.clock_out(conn, args.staff, args.at, day_of(args.on))


def _staff_leave(conn, args):
    return staff.leave(conn, args.staff, day_of(args.on))


def _hours(conn, args):
    return staff.hours(conn, args.month)


def _lend(conn, args):
    return key_loans.lend(conn, args.unit, args.borrower, day_of(args.on))


def _key_back(conn, args):
    return key_loans.give_back(conn, args.unit, day_of(args.on))


def _keys_out(conn, args):
    return key_loans.outstanding(conn, day_of(args.on))


def _reason(conn, args):
    return move_out_reasons.record(conn, args.lease, args.reason, day_of(args.on))


def _reasons(conn, args):
    return move_out_reasons.report(conn, args.start, args.end)


def _id_check(conn, args):
    return id_checks.check(conn, args.tenant, args.kind, args.last4, day_of(args.on))


def _unchecked(conn, args):
    return id_checks.unchecked(conn)


def _print_letters(conn, args):
    return mail_merge.print_day(conn, day_of(args.on))


def _export_units(conn, args):
    return units_csv.export(conn)


def register(sub) -> None:
    p = command(sub, "staff-add", _staff_add, "add a staff member: ID NAME --role clerk|manager")
    p.add_argument("staff")
    p.add_argument("name")
    p.add_argument("--role", required=True)
    add_day(p)
    command(sub, "staff", _staff_list, "list staff")
    p = command(sub, "clock-in", _clock_in, "start a shift")
    p.add_argument("staff")
    p.add_argument("--at", required=True)
    add_day(p)
    p = command(sub, "clock-out", _clock_out, "end a shift")
    p.add_argument("staff")
    p.add_argument("--at", required=True)
    add_day(p)
    p = command(sub, "staff-leave", _staff_leave, "a staff member stops working here")
    p.add_argument("staff")
    add_day(p)
    p = command(sub, "hours", _hours, "hours worked in a month")
    p.add_argument("--month", required=True)
    p = command(sub, "lend-key", _lend, "lend a unit's spare key")
    p.add_argument("unit")
    p.add_argument("borrower")
    add_day(p)
    p = command(sub, "key-back", _key_back, "a lent key came back")
    p.add_argument("unit")
    add_day(p)
    p = command(sub, "keys-out", _keys_out, "keys not yet back")
    add_day(p)
    p = command(sub, "move-out-reason", _reason, "why a tenant left")
    p.add_argument("lease", type=int)
    p.add_argument("reason")
    add_day(p)
    p = command(sub, "move-out-reasons", _reasons, "move-out reasons between two days")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p = command(sub, "id-check", _id_check, "record a photo id check")
    p.add_argument("tenant")
    p.add_argument("--kind", required=True)
    p.add_argument("--last4", required=True)
    add_day(p)
    command(sub, "unchecked", _unchecked, "tenants with an open lease and no id check")
    p = command(sub, "print-letters", _print_letters, "print the letters written on a day")
    add_day(p)
    command(sub, "export-units", _export_units, "units as CSV")

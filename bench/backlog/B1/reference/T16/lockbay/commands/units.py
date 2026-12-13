"""Unit commands: add-unit, set-rate, units, unit, import-units, out of service, work orders."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import units_csv
from lockbay.services import units, work_orders


def _add(conn, args):
    return units.add(conn, args.unit, args.dims, args.rate, args.climate, day_of(args.on))


def _set_rate(conn, args):
    return units.set_rate(conn, args.unit, args.rate, day_of(args.on))


def _list(conn, args):
    return units.listing(conn, args.size, args.available, args.climate)


def _show(conn, args):
    return units.show(conn, args.unit)


def _out(conn, args):
    return units.take_out_of_service(conn, args.unit, args.reason, day_of(args.on))


def _back(conn, args):
    return units.back_in_service(conn, args.unit, day_of(args.on))


def _import(conn, args):
    return units_csv.import_units(conn, args.file, day_of(args.on))


def _wo_open(conn, args):
    return work_orders.open_order(conn, args.unit, args.text, day_of(args.on))


def _wo_close(conn, args):
    return work_orders.close(conn, args.order, day_of(args.on))


def _wo_list(conn, args):
    return work_orders.listing(conn, args.open)


def register(sub) -> None:
    p = command(sub, "add-unit", _add, "add a unit: ID WIDTHxDEPTH RATE")
    p.add_argument("unit")
    p.add_argument("dims")
    p.add_argument("rate")
    p.add_argument("--climate", action="store_true", help="climate controlled")
    add_day(p)
    p = command(sub, "set-rate", _set_rate, "change a unit's street rate")
    p.add_argument("unit")
    p.add_argument("rate")
    add_day(p)
    p = command(sub, "units", _list, "list units")
    p.add_argument("--size")
    p.add_argument("--available", action="store_true")
    p.add_argument("--climate", action="store_true")
    p = command(sub, "unit", _show, "show one unit")
    p.add_argument("unit")
    p = command(sub, "out-of-service", _out, "take an available unit out of service")
    p.add_argument("unit")
    p.add_argument("reason")
    add_day(p)
    p = command(sub, "back-in-service", _back, "make an out-of-service unit available again")
    p.add_argument("unit")
    add_day(p)
    p = command(sub, "import-units", _import, "add units from a CSV file")
    p.add_argument("file")
    add_day(p)
    p = command(sub, "work-order", _wo_open, "open a work order on a unit")
    p.add_argument("unit")
    p.add_argument("text")
    add_day(p)
    p = command(sub, "close-work-order", _wo_close, "close a work order")
    p.add_argument("order", type=int)
    add_day(p)
    p = command(sub, "work-orders", _wo_list, "list work orders")
    p.add_argument("--open", action="store_true")
